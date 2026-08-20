"""
pages/products.py
------------------
Full CRUD over products_004 (joined with suppliers_004 and inventory_004
for display). Creating a product also creates its inventory_004 row.
"""

import customtkinter as ctk
from ui.widgets import DataTable, Toolbar, FormDialog, confirm_dialog, show_message
from core.db import DatabaseError


class ProductsPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text="Products", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12)
        )

        self.toolbar = Toolbar(self, on_search=self.refresh)
        self.toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.category_filter = self.toolbar.add_filter("Category", ["All"], lambda v: self.refresh())
        self.status_filter = self.toolbar.add_filter("Status", ["All", "Available", "Unavailable"], lambda v: self.refresh())
        self.toolbar.add_button("+ Add Product", self.open_add_dialog)
        self.toolbar.add_button("Delete", self.delete_selected, fg_color="#EF4444", width=90)
        self.toolbar.add_button("Edit", self.open_edit_dialog, width=90)

        self.table = DataTable(
            self,
            columns=[
                ("product_id_004", "ID", 45), ("product_name_004", "Name", 160), ("category_004", "Category", 100),
                ("sale_price_004", "Sale Price", 90), ("member_discount_004", "Discount", 80),
                ("status_004", "Status", 90), ("supplier_name_004", "Supplier", 130),
                ("stock_quantity_004", "Stock", 60),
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
            categories = ["All"] + self.db.get_categories()
            self.category_filter.configure(values=categories)
            rows = self.db.get_products(
                search=self.toolbar.get_search_text(),
                category_004=self.category_filter.get(),
                status_004=self.status_filter.get(),
            )
            for r in rows:
                r["sale_price_004"] = f"${float(r['sale_price_004']):.2f}"
                r["member_discount_004"] = f"{float(r['member_discount_004']) * 100:.0f}%"
                r["supplier_name_004"] = r["supplier_name_004"] or "—"
            self.table.load(rows)
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")

    def _get_suppliers_options(self):
        suppliers = self.db.get_suppliers()
        return {f"{s['supplier_name_004']} (#{s['supplier_id_004']})": s["supplier_id_004"] for s in suppliers}

    def open_add_dialog(self):
        supplier_map = self._get_suppliers_options()
        supplier_labels = ["None"] + list(supplier_map.keys())

        fields = [
            {"key": "product_name_004", "label": "Product Name", "type": "text"},
            {"key": "category_004", "label": "Category", "type": "text"},
            {"key": "description_004", "label": "Description", "type": "textarea"},
            {"key": "purchase_price_004", "label": "Purchase Price", "type": "number", "default": "0.00"},
            {"key": "sale_price_004", "label": "Sale Price", "type": "number", "default": "0.00"},
            {"key": "member_discount_004", "label": "Member Discount (0-1)", "type": "number", "default": "0.00"},
            {"key": "status_004", "label": "Status", "type": "dropdown", "options": ["Available", "Unavailable"]},
            {"key": "supplier", "label": "Supplier", "type": "dropdown", "options": supplier_labels},
            {"key": "stock_quantity_004", "label": "Initial Stock", "type": "number", "default": "0"},
            {"key": "reorder_threshold_004", "label": "Reorder Threshold", "type": "number", "default": "10"},
        ]

        def submit(values):
            if not values.get("product_name_004"):
                return False, "Product name is required."
            supplier_id_004 = supplier_map.get(values["supplier"])
            try:
                self.db.add_product({
                    "product_name_004": values["product_name_004"],
                    "category_004": values.get("category_004"),
                    "description_004": values.get("description_004"),
                    "purchase_price_004": values["purchase_price_004"] or 0,
                    "sale_price_004": values["sale_price_004"] or 0,
                    "member_discount_004": values["member_discount_004"] or 0,
                    "status_004": values["status_004"],
                    "supplier_id_004": supplier_id_004,
                    "stock_quantity_004": int(values["stock_quantity_004"] or 0),
                    "reorder_threshold_004": int(values["reorder_threshold_004"] or 10),
                })
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, "Add Product", fields, submit, submit_label="Add")

    def open_edit_dialog(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select a product to edit.")
            return
        row = self.selected_row
        supplier_map = self._get_suppliers_options()
        supplier_labels = ["None"] + list(supplier_map.keys())
        current_supplier_label = "None"
        for label, sid in supplier_map.items():
            if sid == row.get("supplier_id_004"):
                current_supplier_label = label

        fields = [
            {"key": "product_name_004", "label": "Product Name", "type": "text", "default": row["product_name_004"]},
            {"key": "category_004", "label": "Category", "type": "text", "default": row["category_004"]},
            {"key": "description_004", "label": "Description", "type": "textarea", "default": row.get("description_004", "")},
            {"key": "purchase_price_004", "label": "Purchase Price", "type": "number", "default": row["purchase_price_004"]},
            {"key": "sale_price_004", "label": "Sale Price", "type": "number",
             "default": str(row["sale_price_004"]).replace("$", "")},
            {"key": "member_discount_004", "label": "Member Discount (0-1)", "type": "text",
             "default": str(row["member_discount_004"]).replace("%", "")},
            {"key": "status_004", "label": "Status", "type": "dropdown",
             "options": ["Available", "Unavailable"], "default": row["status_004"]},
            {"key": "supplier", "label": "Supplier", "type": "dropdown",
             "options": supplier_labels, "default": current_supplier_label},
        ]

        def submit(values):
            supplier_id_004 = supplier_map.get(values["supplier"])
            try:
                discount_raw = str(values.get("member_discount_004", "0")).strip()
                discount = float(discount_raw) / 100 if discount_raw and float(discount_raw) > 1 else float(discount_raw or 0)
                self.db.update_product(row["product_id_004"], {
                    "product_name_004": values["product_name_004"],
                    "category_004": values.get("category_004"),
                    "description_004": values.get("description_004"),
                    "purchase_price_004": values["purchase_price_004"] or 0,
                    "sale_price_004": values["sale_price_004"] or 0,
                    "member_discount_004": discount,
                    "status_004": values["status_004"],
                    "supplier_id_004": supplier_id_004,
                })
            except DatabaseError as e:
                return False, str(e)
            self.refresh()
            return True, ""

        FormDialog(self, "Edit Product", fields, submit, submit_label="Save Changes")

    def delete_selected(self):
        if not self.selected_row:
            show_message(self, "No Selection", "Please select a product to delete.")
            return
        if confirm_dialog(self, f"Delete product '{self.selected_row['product_name_004']}'? This cannot be undone."):
            try:
                self.db.delete_product(self.selected_row["product_id_004"])
                self.selected_row = None
                self.refresh()
            except DatabaseError as e:
                show_message(self, "Cannot Delete", str(e), kind="error")
