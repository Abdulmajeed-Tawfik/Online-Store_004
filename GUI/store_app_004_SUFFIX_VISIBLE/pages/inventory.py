"""
pages/inventory.py
-------------------
View + manage inventory_004. Stock is normally decremented automatically
by trg_low_stock_warning_004 when an order is placed; this page lets
staff restock (add quantity_004) and adjust reorder thresholds by hand.
"""

import customtkinter as ctk
from ui.widgets import DataTable, Toolbar, FormDialog, show_message
from core.db import DatabaseError


class InventoryPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text="Inventory", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12)
        )

        self.toolbar = Toolbar(self)
        self.toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.low_only_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self.toolbar, text="Low stock only", variable=self.low_only_var, command=self.refresh
        ).pack(side="left", padx=(12, 0))
        self.toolbar.add_button("Restock", self.open_restock_dialog, width=100)
        self.toolbar.add_button("Edit Settings", self.open_settings_dialog, width=120)

        self.table = DataTable(
            self,
            columns=[
                ("product_id_004", "ID", 45), ("product_name_004", "Product", 170), ("category_004", "Category", 100),
                ("stock_quantity_004", "Stock", 70), ("reorder_threshold_004", "Threshold", 90),
                ("last_restock_date_004", "Last Restock", 150),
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
            rows = self.db.get_inventory(low_stock_only=self.low_only_var.get())
            self.table.load(rows)
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")

    def open_restock_dialog(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select a product to restock.")
            return
        row = self.selected_row
        fields = [
            {"key": "add_quantity", "label": "Quantity to Add", "type": "number", "default": "0"},
        ]

        def submit(values):
            qty = values.get("add_quantity")
            if not qty or qty <= 0:
                return False, "Enter a positive quantity_004."
            try:
                self.db.restock_product(row["product_id_004"], int(qty))
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, f"Restock — {row['product_name_004']}", fields, submit, submit_label="Restock")

    def open_settings_dialog(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select a product first.")
            return
        row = self.selected_row
        fields = [
            {"key": "stock_quantity_004", "label": "Stock Quantity", "type": "number", "default": row["stock_quantity_004"]},
            {"key": "reorder_threshold_004", "label": "Reorder Threshold", "type": "number", "default": row["reorder_threshold_004"]},
        ]

        def submit(values):
            try:
                self.db.update_inventory_settings(
                    row["product_id_004"], int(values["stock_quantity_004"]), int(values["reorder_threshold_004"])
                )
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, f"Inventory Settings — {row['product_name_004']}", fields, submit, submit_label="Save")
