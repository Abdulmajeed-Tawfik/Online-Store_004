"""
pages/orders.py
----------------
Orders CRUD + line items. Creating an order inserts into orders_004 then
order_items_004 (which fires trg_low_stock_warning_004 for each item and
may log to low_stock_alerts_004). Changing status_004 to 'Completed' fires
trg_calc_member_points_004, awarding member points automatically.
"""

import customtkinter as ctk
from ui.widgets import DataTable, Toolbar, FormDialog, confirm_dialog, show_message
from core.db import DatabaseError


class OrdersPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=3)
        self.grid_rowconfigure(4, weight=2)

        ctk.CTkLabel(self, text="Orders", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12)
        )

        self.toolbar = Toolbar(self, on_search=self.refresh)
        self.toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.status_filter = self.toolbar.add_filter(
            "Status", ["All", "Pending", "Processing", "Completed", "Cancelled"], lambda v: self.refresh()
        )
        self.toolbar.add_button("+ New Order", self.open_add_dialog)
        self.toolbar.add_button("Delete", self.delete_selected, fg_color="#EF4444", width=90)
        self.toolbar.add_button("Change Status", self.open_status_dialog, width=120)

        self.table = DataTable(
            self,
            columns=[
                ("order_id_004", "ID", 45), ("customer_name_004", "Customer", 150), ("order_date_004", "Date", 140),
                ("status_004", "Status", 100), ("total_amount_004", "Total", 90), ("points_awarded_004", "Points Given", 100),
            ],
            on_row_select=self._on_select,
        )
        self.table.grid(row=2, column=0, sticky="nsew")

        ctk.CTkLabel(self, text="Order Items", font=ctk.CTkFont(size=15, weight="bold")).grid(
            row=3, column=0, sticky="w", pady=(14, 6)
        )
        self.items_table = DataTable(
            self,
            columns=[("product_name_004", "Product", 180), ("quantity_004", "Qty", 60),
                     ("unit_price_004", "Unit Price", 90), ("subtotal_004", "Subtotal", 90)],
            height=6,
        )
        self.items_table.grid(row=4, column=0, sticky="nsew")

        self.selected_row = None
        self.refresh()

    def _on_select(self, row):
        self.selected_row = row
        try:
            items = self.db.get_order_items(row["order_id_004"])
            for it in items:
                it["unit_price_004"] = f"${float(it['unit_price_004']):.2f}"
                it["subtotal_004"] = f"${float(it['subtotal_004']):.2f}"
            self.items_table.load(items)
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")

    def refresh(self):
        try:
            rows = self.db.get_orders(search=self.toolbar.get_search_text(), status_004=self.status_filter.get())
            for r in rows:
                r["total_amount_004"] = f"${float(r['total_amount_004']):.2f}"
                r["points_awarded_004"] = "Yes" if r["points_awarded_004"] else "No"
            self.table.load(rows)
            self.items_table.load([])
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")

    # ------------------------------------------------------------------
    # Create order (dynamic line-item builder)
    # ------------------------------------------------------------------
    def open_add_dialog(self):
        try:
            customers = self.db.get_customers()
            products = self.db.get_products(status_004="Available")
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")
            return

        if not customers or not products:
            show_message(self, "Cannot Create Order", "You need at least one customer and one available product.")
            return

        customer_map = {f"{c['customer_name_004']} (#{c['customer_id_004']})": c["customer_id_004"] for c in customers}
        product_map = {f"{p['product_name_004']} (${p['sale_price_004']:.2f}, stock {p['stock_quantity_004']})": p for p in products}

        win = ctk.CTkToplevel(self)
        win.title("New Order")
        win.geometry("560x520")
        win.transient(self)
        win.grab_set()

        ctk.CTkLabel(win, text="Customer", anchor="w").pack(fill="x", padx=20, pady=(16, 2))
        customer_var = ctk.CTkOptionMenu(win, values=list(customer_map.keys()))
        customer_var.pack(fill="x", padx=20)

        ctk.CTkLabel(win, text="Add Line Items", font=ctk.CTkFont(weight="bold")).pack(
            anchor="w", padx=20, pady=(16, 4)
        )

        picker_row = ctk.CTkFrame(win, fg_color="transparent")
        picker_row.pack(fill="x", padx=20)
        product_var = ctk.CTkOptionMenu(picker_row, values=list(product_map.keys()), width=320)
        product_var.pack(side="left", fill="x", expand=True)
        qty_entry = ctk.CTkEntry(picker_row, width=60, placeholder_text="Qty")
        qty_entry.pack(side="left", padx=(8, 0))

        cart = []  # list of {"product_id_004","product_name_004","quantity_004","unit_price_004"}
        cart_box = ctk.CTkTextbox(win, height=180)
        cart_box.pack(fill="both", expand=True, padx=20, pady=(10, 6))
        cart_box.configure(state="disabled")

        def render_cart():
            cart_box.configure(state="normal")
            cart_box.delete("1.0", "end")
            total = 0.0
            for item in cart:
                line_total = item["quantity_004"] * item["unit_price_004"]
                total += line_total
                cart_box.insert(
                    "end",
                    f"{item['product_name_004']}  x{item['quantity_004']}  "
                    f"@ ${item['unit_price_004']:.2f}  = ${line_total:.2f}\n",
                )
            cart_box.insert("end", f"\nORDER TOTAL: ${total:.2f}")
            cart_box.configure(state="disabled")

        def add_to_cart():
            label = product_var.get()
            product = product_map.get(label)
            qty_text = qty_entry.get().strip()
            if not product or not qty_text.isdigit() or int(qty_text) <= 0:
                show_message(win, "Invalid Item", "Pick a product and a valid positive quantity_004.")
                return
            qty = int(qty_text)
            if qty > product["stock_quantity_004"]:
                show_message(win, "Insufficient Stock", f"Only {product['stock_quantity_004']} in stock.")
                return
            cart.append({
                "product_id_004": product["product_id_004"],
                "product_name_004": product["product_name_004"],
                "quantity_004": qty,
                "unit_price_004": float(product["sale_price_004"]),
            })
            qty_entry.delete(0, "end")
            render_cart()

        ctk.CTkButton(picker_row, text="+ Add Item", width=100, command=add_to_cart).pack(side="left", padx=(8, 0))

        error_label = ctk.CTkLabel(win, text="", text_color="#EF4444")
        error_label.pack()

        def submit_order():
            if not cart:
                error_label.configure(text="Add at least one line item.")
                return
            customer_id_004 = customer_map[customer_var.get()]
            try:
                self.db.create_order(customer_id_004, cart)
            except DatabaseError as e:
                error_label.configure(text=str(e))
                return
            win.destroy()
            self.refresh()

        btn_row = ctk.CTkFrame(win, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(0, 16))
        ctk.CTkButton(btn_row, text="Cancel", fg_color="gray40", command=win.destroy).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btn_row, text="Create Order", command=submit_order).pack(side="right")

    # ------------------------------------------------------------------
    def open_status_dialog(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select an order first.")
            return
        row = self.selected_row
        fields = [
            {"key": "status_004", "label": "New Status", "type": "dropdown",
             "options": ["Pending", "Processing", "Completed", "Cancelled"]},
        ]

        def submit(values):
            try:
                self.db.update_order_status(row["order_id_004"], values["status_004"])
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, f"Update Status — Order #{row['order_id_004']}", fields, submit, submit_label="Update")

    def delete_selected(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select an order to delete.")
            return
        if confirm_dialog(self, f"Delete Order #{self.selected_row['order_id_004']}? "
                                 f"Its items and payment will be cascaded and deleted too."):
            try:
                self.db.delete_order(self.selected_row["order_id_004"])
                self.selected_row = None
                self.refresh()
            except DatabaseError as e:
                show_message(self, "Cannot Delete", str(e), kind="error")
