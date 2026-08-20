"""
pages/administration.py
-------------------------
For the "Administration" section of the brief: lets an instructor/admin
inspect the live schema (tables, views, triggers, indexes, foreign keys)
straight from information_schema, and review the two trigger-fed audit
logs (points_records_004, low_stock_alerts_004).
"""

import customtkinter as ctk
from ui.widgets import DataTable, show_message
from core.db import DatabaseError

SECTIONS = [
    "Tables",
    "Views",
    "Triggers",
    "Indexes",
    "Foreign Keys",
    "Points Records (log)",
    "Low Stock Alerts (log)",
]


class AdministrationPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text="Administration", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12)
        )

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(toolbar, text="View:").pack(side="left", padx=(0, 8))
        self.section_menu = ctk.CTkOptionMenu(toolbar, values=SECTIONS, command=lambda v: self.load_section())
        self.section_menu.pack(side="left")
        ctk.CTkButton(toolbar, text="↻ Refresh", width=100, command=self.load_section).pack(side="left", padx=(8, 0))

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=2, column=0, sticky="nsew")
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(0, weight=1)
        self.table = DataTable(self.body, columns=[("c0", " ", 100)], height=20)
        self.table.grid(row=0, column=0, sticky="nsew")

        self.load_section()

    def _set_columns(self, columns):
        self.table.destroy()
        self.table = DataTable(self.body, columns=columns, height=20)
        self.table.grid(row=0, column=0, sticky="nsew")

    def load_section(self):
        section = self.section_menu.get()
        try:
            if section == "Tables":
                rows = self.db.get_tables_info()
                self._set_columns([("table_name", "Table", 200), ("table_rows", "Approx Rows", 110),
                                    ("engine", "Engine", 90), ("create_time", "Created", 160)])
                self.table.load(rows)

            elif section == "Views":
                rows = self.db.get_views_info()
                for r in rows:
                    definition = r.get("view_definition") or ""
                    r["view_definition"] = definition[:120] + ("..." if len(definition) > 120 else "")
                self._set_columns([("view_name", "View", 220), ("view_definition", "Definition (preview)", 400)])
                self.table.load(rows)

            elif section == "Triggers":
                rows = self.db.get_triggers_info()
                self._set_columns([("trigger_name", "Trigger", 220), ("action_timing", "Timing", 80),
                                    ("event_manipulation", "Event", 90), ("event_object_table", "Table", 160)])
                self.table.load(rows)

            elif section == "Indexes":
                rows = self.db.get_indexes_info()
                for r in rows:
                    r["non_unique"] = "No" if r["non_unique"] == 0 else "Yes"
                self._set_columns([("table_name", "Table", 160), ("index_name", "Index", 200),
                                    ("column_name", "Column", 140), ("non_unique", "Non-Unique", 90)])
                self.table.load(rows)

            elif section == "Foreign Keys":
                rows = self.db.get_foreign_keys_info()
                self._set_columns([("table_name", "Table", 160), ("column_name", "Column", 140),
                                    ("referenced_table_name", "References Table", 170),
                                    ("referenced_column_name", "References Column", 150)])
                self.table.load(rows)

            elif section == "Points Records (log)":
                rows = self.db.get_points_records()
                self._set_columns([("customer_name_004", "Customer", 160), ("order_id_004", "Order", 70),
                                    ("points_earned_004", "Points", 70), ("record_date_004", "Date", 160)])
                self.table.load(rows)

            elif section == "Low Stock Alerts (log)":
                rows = self.db.get_low_stock_alerts()
                self._set_columns([("product_name_004", "Product", 160), ("current_stock_004", "Stock", 70),
                                    ("threshold_004", "Threshold", 80), ("alert_date_004", "Date", 150),
                                    ("message_004", "Message", 260)])
                self.table.load(rows)
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")
