"""
pages/suppliers.py
-------------------
Full CRUD over suppliers_004.
"""

import customtkinter as ctk
from ui.widgets import DataTable, Toolbar, FormDialog, confirm_dialog, show_message
from core.db import DatabaseError


class SuppliersPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text="Suppliers", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12)
        )

        self.toolbar = Toolbar(self, on_search=self.refresh)
        self.toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.toolbar.add_button("+ Add Supplier", self.open_add_dialog)
        self.toolbar.add_button("Delete", self.delete_selected, fg_color="#EF4444", width=90)
        self.toolbar.add_button("Edit", self.open_edit_dialog, width=90)

        self.table = DataTable(
            self,
            columns=[
                ("supplier_id_004", "ID", 45), ("supplier_name_004", "Supplier", 170),
                ("contact_person_004", "Contact", 140), ("phone_004", "Phone", 110), ("email_004", "Email", 190),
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
            rows = self.db.get_suppliers(search=self.toolbar.get_search_text())
            self.table.load(rows)
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")

    def open_add_dialog(self):
        fields = [
            {"key": "supplier_name_004", "label": "Supplier Name", "type": "text"},
            {"key": "contact_person_004", "label": "Contact Person", "type": "text"},
            {"key": "phone_004", "label": "Phone", "type": "text"},
            {"key": "email_004", "label": "Email", "type": "text"},
            {"key": "address_004", "label": "Address", "type": "textarea"},
        ]

        def submit(values):
            if not values.get("supplier_name_004"):
                return False, "Supplier name is required."
            try:
                self.db.add_supplier(values)
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, "Add Supplier", fields, submit, submit_label="Add")

    def open_edit_dialog(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select a supplier to edit.")
            return
        row = self.selected_row
        fields = [
            {"key": "supplier_name_004", "label": "Supplier Name", "type": "text", "default": row["supplier_name_004"]},
            {"key": "contact_person_004", "label": "Contact Person", "type": "text", "default": row.get("contact_person_004", "")},
            {"key": "phone_004", "label": "Phone", "type": "text", "default": row.get("phone_004", "")},
            {"key": "email_004", "label": "Email", "type": "text", "default": row.get("email_004", "")},
            {"key": "address_004", "label": "Address", "type": "textarea", "default": row.get("address_004", "")},
        ]

        def submit(values):
            try:
                self.db.update_supplier(row["supplier_id_004"], values)
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, "Edit Supplier", fields, submit, submit_label="Save Changes")

    def delete_selected(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select a supplier to delete.")
            return
        if confirm_dialog(self, f"Delete supplier '{self.selected_row['supplier_name_004']}'? "
                                 f"Their products will have supplier set to NULL."):
            try:
                self.db.delete_supplier(self.selected_row["supplier_id_004"])
                self.selected_row = None
                self.refresh()
            except DatabaseError as e:
                show_message(self, "Cannot Delete", str(e), kind="error")
