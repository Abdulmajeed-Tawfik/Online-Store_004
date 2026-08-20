"""
pages/payments.py
------------------
Full view of payments_004 (1:1 with orders_004), plus the ability to
record a payment for an order that doesn't have one yet, and to update
payment status_004 (Pending / Paid / Refunded).
"""

import customtkinter as ctk
from ui.widgets import DataTable, Toolbar, FormDialog, show_message
from core.db import DatabaseError


class PaymentsPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text="Payments", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12)
        )

        self.toolbar = Toolbar(self)
        self.toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.status_filter = self.toolbar.add_filter(
            "Status", ["All", "Pending", "Paid", "Refunded"], lambda v: self.refresh()
        )
        self.toolbar.add_button("+ Record Payment", self.open_add_dialog)
        self.toolbar.add_button("Update Status", self.open_status_dialog, width=120)

        self.table = DataTable(
            self,
            columns=[
                ("payment_id_004", "ID", 45), ("order_id_004", "Order", 60), ("customer_name_004", "Customer", 150),
                ("payment_date_004", "Date", 140), ("amount_004", "Amount", 90),
                ("payment_method_004", "Method", 100), ("payment_status_004", "Status", 90),
            ],
            on_row_select=self._on_select,
        )
        self.table.grid(row=2, column=0, sticky="nsew")

        self.selected_row = None
        self.refresh()

    def _on_select(self, row):
        self.selected_row = row

    def refresh(self):
        try:
            rows = self.db.get_payments(status_004=self.status_filter.get())
            for r in rows:
                r["amount_004"] = f"${float(r['amount_004']):.2f}"
            self.table.load(rows)
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")

    def open_add_dialog(self):
        try:
            unpaid_orders = self.db.orders_without_payment()
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")
            return
        if not unpaid_orders:
            show_message(self, "Nothing to Pay", "Every order already has a payment record.")
            return

        order_map = {
            f"Order #{o['order_id_004']} — {o['customer_name_004']} (${float(o['total_amount_004']):.2f})": o
            for o in unpaid_orders
        }
        fields = [
            {"key": "order", "label": "Order", "type": "dropdown", "options": list(order_map.keys())},
            {"key": "amount_004", "label": "Amount", "type": "number", "default": "0.00"},
            {"key": "payment_method_004", "label": "Method", "type": "dropdown",
             "options": ["Cash", "CreditCard", "DebitCard", "MobilePay"]},
            {"key": "payment_status_004", "label": "Status", "type": "dropdown",
             "options": ["Pending", "Paid", "Refunded"]},
        ]

        def submit(values):
            order = order_map[values["order"]]
            try:
                self.db.add_payment(
                    order["order_id_004"], values["amount_004"] or float(order["total_amount_004"]),
                    values["payment_method_004"], values["payment_status_004"]
                )
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, "Record Payment", fields, submit, submit_label="Save")

    def open_status_dialog(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select a payment first.")
            return
        row = self.selected_row
        fields = [
            {"key": "payment_status_004", "label": "New Status", "type": "dropdown",
             "options": ["Pending", "Paid", "Refunded"]},
        ]

        def submit(values):
            try:
                self.db.update_payment_status(row["payment_id_004"], values["payment_status_004"])
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, f"Update Payment #{row['payment_id_004']}", fields, submit, submit_label="Update")
