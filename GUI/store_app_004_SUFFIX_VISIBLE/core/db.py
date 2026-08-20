"""
core/db.py
----------
Single point of contact between the GUI and the MySQL database.

The schema (online_store_004) already exists and is NOT modified by this
application. This module only ever SELECTs / INSERTs / UPDATEs / DELETEs
rows, and lets the database's own triggers do their job:

  trg_low_stock_warning_004   -> fires on INSERT INTO order_items_004
  trg_calc_member_points_004  -> fires on UPDATE of orders_004.status_004

Every public method returns plain Python data (list[dict] / dict / int)
so the UI layer never has to know anything about mysql-connector.
"""

import mysql.connector
from mysql.connector import Error as MySQLError


class DatabaseError(Exception):
    """Raised for any DB failure the UI should show to the user."""
    pass


class Database:
    def __init__(self, config: dict):
        """config is the 'db' sub-dict from core.config.load_config()."""
        self.config = config
        self.conn = None

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------
    def connect(self):
        try:
            self.conn = mysql.connector.connect(
                host=self.config.get("host", "localhost"),
                port=int(self.config.get("port", 3306)),
                user=self.config.get("user", "root"),
                password=self.config.get("password", ""),
                database=self.config.get("database", ""),
                autocommit=True,
                connection_timeout=6,
            )
            return True
        except MySQLError as e:
            self.conn = None
            raise DatabaseError(str(e))

    def disconnect(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except MySQLError:
                pass
            self.conn = None

    def is_connected(self) -> bool:
        try:
            return self.conn is not None and self.conn.is_connected()
        except MySQLError:
            return False

    @staticmethod
    def test_connection(config: dict) -> tuple[bool, str]:
        """Try a throwaway connection. Returns (success, message)."""
        try:
            conn = mysql.connector.connect(
                host=config.get("host", "localhost"),
                port=int(config.get("port", 3306)),
                user=config.get("user", "root"),
                password=config.get("password", ""),
                database=config.get("database", ""),
                connection_timeout=6,
            )
            server_info = conn.get_server_info()
            conn.close()
            return True, f"Connected successfully (MySQL server {server_info})"
        except MySQLError as e:
            return False, str(e)

    # ------------------------------------------------------------------
    # Low level helpers
    # ------------------------------------------------------------------
    def _cursor(self):
        if not self.is_connected():
            self.connect()
        return self.conn.cursor(dictionary=True)

    def fetch_all(self, query: str, params: tuple = None) -> list:
        try:
            cur = self._cursor()
            cur.execute(query, params or ())
            rows = cur.fetchall()
            cur.close()
            return rows
        except MySQLError as e:
            raise DatabaseError(str(e))

    def fetch_one(self, query: str, params: tuple = None):
        try:
            cur = self._cursor()
            cur.execute(query, params or ())
            row = cur.fetchone()
            cur.close()
            return row
        except MySQLError as e:
            raise DatabaseError(str(e))

    def execute(self, query: str, params: tuple = None) -> dict:
        """For INSERT/UPDATE/DELETE. Returns {'lastrowid', 'rowcount'}."""
        try:
            if not self.is_connected():
                self.connect()
            cur = self.conn.cursor()
            cur.execute(query, params or ())
            result = {"lastrowid": cur.lastrowid, "rowcount": cur.rowcount}
            cur.close()
            return result
        except MySQLError as e:
            raise DatabaseError(str(e))

    def run_raw(self, sql: str):
        """
        Used by the Query Explorer page. Executes ANY statement the user
        types. Returns (columns, rows, rowcount, is_select).
        """
        try:
            if not self.is_connected():
                self.connect()
            cur = self.conn.cursor(dictionary=True)
            cur.execute(sql)
            is_select = cur.with_rows
            if is_select:
                rows = cur.fetchall()
                columns = cur.column_names
                cur.close()
                return list(columns), rows, len(rows), True
            else:
                rowcount = cur.rowcount
                cur.close()
                return [], [], rowcount, False
        except MySQLError as e:
            raise DatabaseError(str(e))

    # ------------------------------------------------------------------
    # DASHBOARD
    # ------------------------------------------------------------------
    def get_dashboard_stats(self) -> dict:
        total_products = self.fetch_one("SELECT COUNT(*) AS c FROM products_004")["c"]
        total_customers = self.fetch_one("SELECT COUNT(*) AS c FROM customers_004")["c"]
        total_orders = self.fetch_one("SELECT COUNT(*) AS c FROM orders_004")["c"]
        total_suppliers = self.fetch_one("SELECT COUNT(*) AS c FROM suppliers_004")["c"]
        revenue_004 = self.fetch_one(
            "SELECT IFNULL(SUM(amount_004),0) AS r FROM payments_004 WHERE payment_status_004='Paid'"
        )["r"]
        low_stock = self.fetch_one(
            "SELECT COUNT(*) AS c FROM inventory_004 WHERE stock_quantity_004 < reorder_threshold_004"
        )["c"]
        pending_payments = self.fetch_one(
            "SELECT COUNT(*) AS c FROM payments_004 WHERE payment_status_004='Pending'"
        )["c"]
        pending_orders = self.fetch_one(
            "SELECT COUNT(*) AS c FROM orders_004 WHERE status_004='Pending'"
        )["c"]
        recent_orders = self.fetch_all(
            """SELECT o.order_id_004, c.customer_name_004, o.order_date_004, o.status_004, o.total_amount_004
               FROM orders_004 o JOIN customers_004 c ON o.customer_id_004 = c.customer_id_004
               ORDER BY o.order_date_004 DESC LIMIT 8"""
        )
        recent_alerts = self.fetch_all(
            """SELECT a.alert_id_004, p.product_name_004, a.current_stock_004, a.threshold_004, a.alert_date_004
               FROM low_stock_alerts_004 a JOIN products_004 p ON a.product_id_004 = p.product_id_004
               ORDER BY a.alert_date_004 DESC LIMIT 5"""
        )
        return {
            "total_products": total_products,
            "total_customers": total_customers,
            "total_orders": total_orders,
            "total_suppliers": total_suppliers,
            "revenue_004": float(revenue_004),
            "low_stock": low_stock,
            "pending_payments": pending_payments,
            "pending_orders": pending_orders,
            "recent_orders": recent_orders,
            "recent_alerts": recent_alerts,
        }

    # ------------------------------------------------------------------
    # SUPPLIERS
    # ------------------------------------------------------------------
    def get_suppliers(self, search: str = "") -> list:
        if search:
            like = f"%{search}%"
            return self.fetch_all(
                """SELECT * FROM suppliers_004
                   WHERE supplier_name_004 LIKE %s OR contact_person_004 LIKE %s OR email_004 LIKE %s
                   ORDER BY supplier_id_004""",
                (like, like, like),
            )
        return self.fetch_all("SELECT * FROM suppliers_004 ORDER BY supplier_id_004")

    def add_supplier(self, data: dict) -> int:
        r = self.execute(
            """INSERT INTO suppliers_004 (supplier_name_004, contact_person_004, phone_004, email_004, address_004)
               VALUES (%s,%s,%s,%s,%s)""",
            (data["supplier_name_004"], data.get("contact_person_004"), data.get("phone_004"),
             data.get("email_004"), data.get("address_004")),
        )
        return r["lastrowid"]

    def update_supplier(self, supplier_id_004: int, data: dict):
        self.execute(
            """UPDATE suppliers_004 SET supplier_name_004=%s, contact_person_004=%s, phone_004=%s,
               email_004=%s, address_004=%s WHERE supplier_id_004=%s""",
            (data["supplier_name_004"], data.get("contact_person_004"), data.get("phone_004"),
             data.get("email_004"), data.get("address_004"), supplier_id_004),
        )

    def delete_supplier(self, supplier_id_004: int):
        self.execute("DELETE FROM suppliers_004 WHERE supplier_id_004=%s", (supplier_id_004,))

    # ------------------------------------------------------------------
    # PRODUCTS
    # ------------------------------------------------------------------
    def get_products(self, search: str = "", category_004: str = "All", status_004: str = "All") -> list:
        query = """
            SELECT p.product_id_004, p.product_name_004, p.category_004, p.description_004,
                   p.purchase_price_004, p.sale_price_004, p.member_discount_004, p.status_004,
                   s.supplier_name_004, p.supplier_id_004,
                   IFNULL(i.stock_quantity_004, 0) AS stock_quantity_004,
                   IFNULL(i.reorder_threshold_004, 0) AS reorder_threshold_004
            FROM products_004 p
            LEFT JOIN suppliers_004 s ON p.supplier_id_004 = s.supplier_id_004
            LEFT JOIN inventory_004 i ON p.product_id_004 = i.product_id_004
            WHERE 1=1
        """
        params = []
        if search:
            query += " AND (p.product_name_004 LIKE %s OR p.description_004 LIKE %s)"
            params += [f"%{search}%", f"%{search}%"]
        if category_004 and category_004 != "All":
            query += " AND p.category_004 = %s"
            params.append(category_004)
        if status_004 and status_004 != "All":
            query += " AND p.status_004 = %s"
            params.append(status_004)
        query += " ORDER BY p.product_id_004"
        return self.fetch_all(query, tuple(params))

    def get_categories(self) -> list:
        rows = self.fetch_all(
            "SELECT DISTINCT category_004 FROM products_004 WHERE category_004 IS NOT NULL ORDER BY category_004"
        )
        return [r["category_004"] for r in rows]

    def add_product(self, data: dict) -> int:
        r = self.execute(
            """INSERT INTO products_004
               (product_name_004, category_004, description_004, purchase_price_004, sale_price_004,
                member_discount_004, status_004, supplier_id_004)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (data["product_name_004"], data.get("category_004"), data.get("description_004"),
             data["purchase_price_004"], data["sale_price_004"], data.get("member_discount_004", 0),
             data.get("status_004", "Available"), data.get("supplier_id_004")),
        )
        product_id_004 = r["lastrowid"]
        # Every product needs an inventory row; create one with the stock given (or 0).
        self.execute(
            """INSERT INTO inventory_004 (product_id_004, stock_quantity_004, reorder_threshold_004)
               VALUES (%s,%s,%s)""",
            (product_id_004, data.get("stock_quantity_004", 0), data.get("reorder_threshold_004", 10)),
        )
        return product_id_004

    def update_product(self, product_id_004: int, data: dict):
        self.execute(
            """UPDATE products_004 SET product_name_004=%s, category_004=%s, description_004=%s,
               purchase_price_004=%s, sale_price_004=%s, member_discount_004=%s, status_004=%s, supplier_id_004=%s
               WHERE product_id_004=%s""",
            (data["product_name_004"], data.get("category_004"), data.get("description_004"),
             data["purchase_price_004"], data["sale_price_004"], data.get("member_discount_004", 0),
             data.get("status_004", "Available"), data.get("supplier_id_004"), product_id_004),
        )

    def delete_product(self, product_id_004: int):
        self.execute("DELETE FROM products_004 WHERE product_id_004=%s", (product_id_004,))

    # ------------------------------------------------------------------
    # INVENTORY
    # ------------------------------------------------------------------
    def get_inventory(self, low_stock_only: bool = False) -> list:
        query = """
            SELECT i.inventory_id_004, p.product_id_004, p.product_name_004, p.category_004,
                   i.stock_quantity_004, i.reorder_threshold_004, i.last_restock_date_004
            FROM inventory_004 i JOIN products_004 p ON i.product_id_004 = p.product_id_004
        """
        if low_stock_only:
            query += " WHERE i.stock_quantity_004 < i.reorder_threshold_004"
        query += " ORDER BY i.stock_quantity_004 ASC"
        return self.fetch_all(query)

    def restock_product(self, product_id_004: int, add_quantity: int):
        self.execute(
            """UPDATE inventory_004
               SET stock_quantity_004 = stock_quantity_004 + %s, last_restock_date_004 = NOW()
               WHERE product_id_004 = %s""",
            (add_quantity, product_id_004),
        )

    def update_inventory_settings(self, product_id_004: int, stock_quantity_004: int, reorder_threshold_004: int):
        self.execute(
            """UPDATE inventory_004 SET stock_quantity_004=%s, reorder_threshold_004=%s
               WHERE product_id_004=%s""",
            (stock_quantity_004, reorder_threshold_004, product_id_004),
        )

    # ------------------------------------------------------------------
    # CUSTOMERS
    # ------------------------------------------------------------------
    def get_customers(self, search: str = "") -> list:
        query = "SELECT * FROM customers_004 WHERE 1=1"
        params = []
        if search:
            query += " AND (customer_name_004 LIKE %s OR email_004 LIKE %s OR phone_004 LIKE %s)"
            params += [f"%{search}%", f"%{search}%", f"%{search}%"]
        query += " ORDER BY customer_id_004"
        return self.fetch_all(query, tuple(params))

    def add_customer(self, data: dict) -> int:
        r = self.execute(
            """INSERT INTO customers_004 (customer_name_004, email_004, phone_004, address_004, is_member_004)
               VALUES (%s,%s,%s,%s,%s)""",
            (data["customer_name_004"], data["email_004"], data.get("phone_004"),
             data.get("address_004"), data.get("is_member_004", True)),
        )
        return r["lastrowid"]

    def update_customer(self, customer_id_004: int, data: dict):
        self.execute(
            """UPDATE customers_004 SET customer_name_004=%s, email_004=%s, phone_004=%s,
               address_004=%s, is_member_004=%s WHERE customer_id_004=%s""",
            (data["customer_name_004"], data["email_004"], data.get("phone_004"),
             data.get("address_004"), data.get("is_member_004", True), customer_id_004),
        )

    def delete_customer(self, customer_id_004: int):
        self.execute("DELETE FROM customers_004 WHERE customer_id_004=%s", (customer_id_004,))

    # ------------------------------------------------------------------
    # ORDERS  (+ order_items)
    # ------------------------------------------------------------------
    def get_orders(self, search: str = "", status_004: str = "All") -> list:
        query = """
            SELECT o.order_id_004, c.customer_name_004, o.order_date_004, o.status_004,
                   o.total_amount_004, o.points_awarded_004, o.customer_id_004
            FROM orders_004 o JOIN customers_004 c ON o.customer_id_004 = c.customer_id_004
            WHERE 1=1
        """
        params = []
        if search:
            query += " AND c.customer_name_004 LIKE %s"
            params.append(f"%{search}%")
        if status_004 and status_004 != "All":
            query += " AND o.status_004 = %s"
            params.append(status_004)
        query += " ORDER BY o.order_date_004 DESC"
        return self.fetch_all(query, tuple(params))

    def get_order_items(self, order_id_004: int) -> list:
        return self.fetch_all(
            """SELECT oi.order_item_id_004, p.product_name_004, oi.quantity_004, oi.unit_price_004, oi.subtotal_004
               FROM order_items_004 oi JOIN products_004 p ON oi.product_id_004 = p.product_id_004
               WHERE oi.order_id_004 = %s""",
            (order_id_004,),
        )

    def create_order(self, customer_id_004: int, items: list) -> int:
        """
        items: list of {"product_id_004": int, "quantity_004": int, "unit_price_004": float}
        Inserting each order_item fires trg_low_stock_warning_004, which
        decrements inventory_004.stock_quantity_004 and may log a low-stock alert.
        """
        order_result = self.execute(
            "INSERT INTO orders_004 (customer_id_004, status_004, total_amount_004) VALUES (%s,'Pending',0)",
            (customer_id_004,),
        )
        order_id_004 = order_result["lastrowid"]

        for item in items:
            self.execute(
                """INSERT INTO order_items_004 (order_id_004, product_id_004, quantity_004, unit_price_004)
                   VALUES (%s,%s,%s,%s)""",
                (order_id_004, item["product_id_004"], item["quantity_004"], item["unit_price_004"]),
            )

        self.execute(
            """UPDATE orders_004 SET total_amount_004 =
               (SELECT SUM(subtotal_004) FROM order_items_004 WHERE order_id_004=%s)
               WHERE order_id_004=%s""",
            (order_id_004, order_id_004),
        )
        return order_id_004

    def update_order_status(self, order_id_004: int, new_status: str):
        """
        Updating to 'Completed' fires trg_calc_member_points_004, which
        awards points to the customer and logs points_records_004 —
        the trigger guards against double-awarding via points_awarded_004.
        """
        self.execute("UPDATE orders_004 SET status_004=%s WHERE order_id_004=%s", (new_status, order_id_004))

    def delete_order(self, order_id_004: int):
        """ON DELETE CASCADE removes order_items_004 and payments_004 rows too."""
        self.execute("DELETE FROM orders_004 WHERE order_id_004=%s", (order_id_004,))

    # ------------------------------------------------------------------
    # PAYMENTS
    # ------------------------------------------------------------------
    def get_payments(self, status_004: str = "All") -> list:
        query = """
            SELECT pay.payment_id_004, pay.order_id_004, c.customer_name_004, pay.payment_date_004,
                   pay.amount_004, pay.payment_method_004, pay.payment_status_004
            FROM payments_004 pay
            JOIN orders_004 o ON pay.order_id_004 = o.order_id_004
            JOIN customers_004 c ON o.customer_id_004 = c.customer_id_004
            WHERE 1=1
        """
        params = []
        if status_004 and status_004 != "All":
            query += " AND pay.payment_status_004 = %s"
            params.append(status_004)
        query += " ORDER BY pay.payment_date_004 DESC"
        return self.fetch_all(query, tuple(params))

    def add_payment(self, order_id_004: int, amount_004: float, method: str, status_004: str) -> int:
        r = self.execute(
            """INSERT INTO payments_004 (order_id_004, amount_004, payment_method_004, payment_status_004)
               VALUES (%s,%s,%s,%s)""",
            (order_id_004, amount_004, method, status_004),
        )
        return r["lastrowid"]

    def update_payment_status(self, payment_id_004: int, status_004: str):
        self.execute("UPDATE payments_004 SET payment_status_004=%s WHERE payment_id_004=%s", (status_004, payment_id_004))

    def orders_without_payment(self) -> list:
        return self.fetch_all(
            """SELECT o.order_id_004, c.customer_name_004, o.total_amount_004
               FROM orders_004 o
               JOIN customers_004 c ON o.customer_id_004 = c.customer_id_004
               LEFT JOIN payments_004 pay ON o.order_id_004 = pay.order_id_004
               WHERE pay.payment_id_004 IS NULL"""
        )

    # ------------------------------------------------------------------
    # LOGS: points_records_004 / low_stock_alerts_004 (read-only, trigger-fed)
    # ------------------------------------------------------------------
    def get_points_records(self) -> list:
        return self.fetch_all(
            """SELECT pr.record_id_004, c.customer_name_004, pr.order_id_004, pr.points_earned_004, pr.record_date_004
               FROM points_records_004 pr JOIN customers_004 c ON pr.customer_id_004 = c.customer_id_004
               ORDER BY pr.record_date_004 DESC"""
        )

    def get_low_stock_alerts(self) -> list:
        return self.fetch_all(
            """SELECT a.alert_id_004, p.product_name_004, a.current_stock_004, a.threshold_004, a.alert_date_004, a.message_004
               FROM low_stock_alerts_004 a JOIN products_004 p ON a.product_id_004 = p.product_id_004
               ORDER BY a.alert_date_004 DESC"""
        )

    # ------------------------------------------------------------------
    # REPORTS  (built-in views + aggregate reports)
    # ------------------------------------------------------------------
    def get_view_cashier_product_info(self) -> list:
        return self.fetch_all("SELECT * FROM vw_cashier_product_info_004")

    def get_view_product_sales_stats(self) -> list:
        return self.fetch_all("SELECT * FROM vw_product_sales_stats_004")

    def get_view_member_discount_products(self) -> list:
        return self.fetch_all("SELECT * FROM vw_member_discount_products_004")

    def get_revenue_by_supplier(self) -> list:
        return self.fetch_all(
            """SELECT s.supplier_name_004, IFNULL(SUM(oi.subtotal_004),0) AS revenue_generated_004
               FROM suppliers_004 s
               LEFT JOIN products_004 p ON s.supplier_id_004 = p.supplier_id_004
               LEFT JOIN order_items_004 oi ON p.product_id_004 = oi.product_id_004
               LEFT JOIN orders_004 o ON oi.order_id_004 = o.order_id_004 AND o.status_004='Completed'
               GROUP BY s.supplier_name_004 ORDER BY revenue_generated_004 DESC"""
        )

    def get_top_customers(self, limit: int = 10) -> list:
        return self.fetch_all(
            """SELECT c.customer_name_004, SUM(o.total_amount_004) AS total_spent_004, COUNT(o.order_id_004) AS num_orders_004
               FROM customers_004 c JOIN orders_004 o ON c.customer_id_004 = o.customer_id_004
               WHERE o.status_004 = 'Completed'
               GROUP BY c.customer_name_004 ORDER BY total_spent_004 DESC LIMIT %s""",
            (limit,),
        )

    def get_monthly_sales_trend(self) -> list:
        return self.fetch_all(
            """SELECT DATE_FORMAT(o.order_date_004, '%%Y-%%m') AS month_004,
                      SUM(o.total_amount_004) AS revenue_004, COUNT(*) AS num_orders_004
               FROM orders_004 o
               WHERE o.status_004 = 'Completed'
               GROUP BY month_004 ORDER BY month_004"""
        )

    def get_orders_by_status(self) -> list:
        return self.fetch_all(
            "SELECT status_004, COUNT(*) AS c FROM orders_004 GROUP BY status_004"
        )

    # ------------------------------------------------------------------
    # ADMINISTRATION  (schema introspection via information_schema)
    # ------------------------------------------------------------------
    def get_tables_info(self) -> list:
        return self.fetch_all(
            """SELECT table_name, table_rows, engine, create_time
               FROM information_schema.tables
               WHERE table_schema = %s AND table_type='BASE TABLE'
               ORDER BY table_name""",
            (self.config.get("database"),),
        )

    def get_views_info(self) -> list:
        return self.fetch_all(
            """SELECT table_name AS view_name, view_definition
               FROM information_schema.views
               WHERE table_schema = %s ORDER BY table_name""",
            (self.config.get("database"),),
        )

    def get_triggers_info(self) -> list:
        return self.fetch_all(
            """SELECT trigger_name, event_manipulation, event_object_table, action_timing
               FROM information_schema.triggers
               WHERE trigger_schema = %s ORDER BY trigger_name""",
            (self.config.get("database"),),
        )

    def get_indexes_info(self) -> list:
        return self.fetch_all(
            """SELECT table_name, index_name, column_name, non_unique
               FROM information_schema.statistics
               WHERE table_schema = %s ORDER BY table_name, index_name, seq_in_index""",
            (self.config.get("database"),),
        )

    def get_foreign_keys_info(self) -> list:
        return self.fetch_all(
            """SELECT table_name, column_name, referenced_table_name, referenced_column_name
               FROM information_schema.key_column_usage
               WHERE table_schema = %s AND referenced_table_name IS NOT NULL
               ORDER BY table_name""",
            (self.config.get("database"),),
        )
