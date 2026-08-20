"""
pages/customers.py
-------------------
Full CRUD over customers_004. total_points_004 is read-only in the UI since
it's maintained by trg_calc_member_points_004, not by hand.
"""

import customtkinter as ctk
from ui.widgets import DataTable, Toolbar, FormDialog, confirm_dialog, show_message
from core.db import DatabaseError


class CustomersPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text="Customers", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12)
        )

        self.toolbar = Toolbar(self, on_search=self.refresh)
        self.toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.toolbar.add_button("+ Add Customer", self.open_add_dialog)
        self.toolbar.add_button("Delete", self.delete_selected, fg_color="#EF4444", width=90)
        self.toolbar.add_button("Edit", self.open_edit_dialog, width=90)

        self.table = DataTable(
            self,
            columns=[
                ("customer_id_004", "ID", 45), ("customer_name_004", "Name", 150), ("email_004", "Email", 190),
                ("phone_004", "Phone", 110), ("is_member_004", "Member", 70), ("total_points_004", "Points", 70),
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
            rows = self.db.get_customers(search=self.toolbar.get_search_text())
            for r in rows:
                r["is_member_004"] = "Yes" if r["is_member_004"] else "No"
            self.table.load(rows)
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")

    def open_add_dialog(self):
        fields = [
            {"key": "customer_name_004", "label": "Full Name", "type": "text"},
            {"key": "email_004", "label": "Email", "type": "text"},
            {"key": "phone_004", "label": "Phone", "type": "text"},
            {"key": "address_004", "label": "Address", "type": "textarea"},
            {"key": "is_member_004", "label": "Is Member", "type": "checkbox", "default": True},
        ]

        def submit(values):
            if not values.get("customer_name_004") or not values.get("email_004"):
                return False, "Name and email_004 are required."
            try:
                self.db.add_customer(values)
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, "Add Customer", fields, submit, submit_label="Add")

    def open_edit_dialog(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select a customer to edit.")
            return
        row = self.selected_row
        fields = [
            {"key": "customer_name_004", "label": "Full Name", "type": "text", "default": row["customer_name_004"]},
            {"key": "email_004", "label": "Email", "type": "text", "default": row["email_004"]},
            {"key": "phone_004", "label": "Phone", "type": "text", "default": row.get("phone_004", "")},
            {"key": "address_004", "label": "Address", "type": "textarea", "default": row.get("address_004", "")},
            {"key": "is_member_004", "label": "Is Member", "type": "checkbox", "default": row["is_member_004"] == "Yes"},
        ]

        def submit(values):
            try:
                self.db.update_customer(row["customer_id_004"], values)
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, "Edit Customer", fields, submit, submit_label="Save Changes")

    def delete_selected(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select a customer to delete.")
            return
        if confirm_dialog(self, f"Delete customer '{self.selected_row['customer_name_004']}'? "
                                 f"All their orders will be cascaded and deleted too."):
            try:
                self.db.delete_customer(self.selected_row["customer_id_004"])
                self.selected_row = None
                self.refresh()
            except DatabaseError as e:
                show_message(self, "Cannot Delete", str(e), kind="error")
