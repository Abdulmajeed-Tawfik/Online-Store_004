"""
pages/query_explorer.py
------------------------
A free-form SQL runner for demonstrations: type any statement, run it,
see results in a table (SELECT) or an affected-rows confirmation
(INSERT/UPDATE/DELETE/etc). Includes a handful of one-click sample
queries pulled straight from the project's own script (single-table,
multi-table joins, subqueries) so a presenter can show them off fast.
"""

import customtkinter as ctk
from ui.widgets import DataTable, confirm_dialog, show_message
from core.db import DatabaseError

SAMPLE_QUERIES = {
    "Available products": "SELECT product_name_004, sale_price_004 FROM products_004 WHERE status_004 = 'Available';",
    "Products per category_004": "SELECT category_004, COUNT(*) AS num_products_004 FROM products_004 GROUP BY category_004;",
    "Members list": "SELECT customer_name_004, email_004 FROM customers_004 WHERE is_member_004 = TRUE;",
    "Low stock items": "SELECT product_id_004, stock_quantity_004 FROM inventory_004 WHERE stock_quantity_004 < 10;",
    "Full order details (JOIN)": (
        "SELECT o.order_id_004, c.customer_name_004, p.product_name_004, oi.quantity_004, oi.subtotal_004\n"
        "FROM orders_004 o\n"
        "JOIN customers_004 c ON o.customer_id_004 = c.customer_id_004\n"
        "JOIN order_items_004 oi ON o.order_id_004 = oi.order_id_004\n"
        "JOIN products_004 p ON oi.product_id_004 = p.product_id_004;"
    ),
    "Spend per customer (GROUP BY)": (
        "SELECT c.customer_name_004, SUM(o.total_amount_004) AS total_spent_004\n"
        "FROM customers_004 c JOIN orders_004 o ON c.customer_id_004 = o.customer_id_004\n"
        "WHERE o.status_004 = 'Completed'\n"
        "GROUP BY c.customer_name_004 ORDER BY total_spent_004 DESC;"
    ),
    "Never-ordered products (subquery)": (
        "SELECT product_name_004 FROM products_004\n"
        "WHERE product_id_004 NOT IN (SELECT DISTINCT product_id_004 FROM order_items_004);"
    ),
    "Above-average spenders (subquery+JOIN)": (
        "SELECT c.customer_name_004, SUM(o.total_amount_004) AS total_spent_004\n"
        "FROM customers_004 c JOIN orders_004 o ON c.customer_id_004 = o.customer_id_004\n"
        "WHERE o.status_004 = 'Completed'\n"
        "GROUP BY c.customer_name_004\n"
        "HAVING SUM(o.total_amount_004) > (\n"
        "    SELECT AVG(t.total_amount_004) FROM orders_004 t WHERE t.status_004 = 'Completed'\n"
        ");"
    ),
}


class QueryExplorerPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(self, text="Query Explorer", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12)
        )

        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        ctk.CTkLabel(top_row, text="Sample queries:").pack(side="left", padx=(0, 8))
        sample_menu = ctk.CTkOptionMenu(
            top_row, values=list(SAMPLE_QUERIES.keys()), command=self._load_sample, width=260
        )
        sample_menu.pack(side="left")
        ctk.CTkButton(top_row, text="▶ Run Query  (Ctrl+Enter)", command=self.run_query, width=180).pack(
            side="right"
        )
        ctk.CTkButton(top_row, text="Clear", fg_color="gray40", width=80, command=self._clear).pack(
            side="right", padx=(0, 8)
        )

        self.sql_box = ctk.CTkTextbox(self, height=140, font=ctk.CTkFont(family="Consolas", size=13))
        self.sql_box.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        self.sql_box.insert("1.0", "SELECT * FROM products_004;")
        self.sql_box.bind("<Control-Return>", lambda e: self.run_query())

        self.status_label = ctk.CTkLabel(self, text="", anchor="w")
        self.status_label.grid(row=3, column=0, sticky="new")

        self.result_container = ctk.CTkFrame(self, fg_color="transparent")
        self.result_container.grid(row=4, column=0, sticky="nsew")
        self.grid_rowconfigure(4, weight=1)
        self.result_container.grid_columnconfigure(0, weight=1)
        self.result_container.grid_rowconfigure(0, weight=1)
        self.table = None

    def _load_sample(self, name):
        self.sql_box.delete("1.0", "end")
        self.sql_box.insert("1.0", SAMPLE_QUERIES[name])

    def _clear(self):
        self.sql_box.delete("1.0", "end")
        self.status_label.configure(text="")
        if self.table:
            self.table.destroy()
            self.table = None

    def run_query(self):
        sql = self.sql_box.get("1.0", "end").strip()
        if not sql:
            return
        is_write = not sql.strip().lower().startswith("select")
        if is_write:
            if not confirm_dialog(
                self, "This statement modifies data (INSERT/UPDATE/DELETE/DDL).\n"
                      "Run it anyway?"
            ):
                return
        try:
            columns, rows, count, is_select = self.db.run_raw(sql)
        except DatabaseError as e:
            self.status_label.configure(text=f"Error: {e}", text_color="#EF4444")
            return

        if self.table:
            self.table.destroy()
            self.table = None

        if is_select:
            self.status_label.configure(text=f"{count} row(s) returned.", text_color="#22C55E")
            cols = [(c, c, 130) for c in columns] or [("c0", " ", 100)]
            self.table = DataTable(self.result_container, columns=cols, height=16)
            self.table.grid(row=0, column=0, sticky="nsew")
            self.table.load(rows)
        else:
            self.status_label.configure(text=f"Statement executed. {count} row(s) affected.", text_color="#22C55E")
