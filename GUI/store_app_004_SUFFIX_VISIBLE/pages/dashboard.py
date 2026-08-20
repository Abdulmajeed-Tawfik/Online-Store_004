"""
pages/dashboard.py
-------------------
Home page: live KPI cards, recent orders, recent low-stock alerts, and a
manual Refresh button. All data comes from Database.get_dashboard_stats().
"""

import customtkinter as ctk
from ui.widgets import StatCard, DataTable
from core.db import DatabaseError


class DashboardPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure((0, 1, 2, 3), weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 16))
        ctk.CTkLabel(header, text="Dashboard", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")

        self.status_label = ctk.CTkLabel(header, text="● Checking connection...", text_color="orange")
        self.status_label.pack(side="right", padx=(0, 12))
        ctk.CTkButton(header, text="↻ Refresh", width=100, command=self.refresh).pack(side="right", padx=(0, 12))

        # --- KPI cards row 1 ---
        self.card_products = StatCard(self, "Total Products", "-", accent="#3B82F6")
        self.card_customers = StatCard(self, "Total Customers", "-", accent="#8B5CF6")
        self.card_orders = StatCard(self, "Total Orders", "-", accent="#F59E0B")
        self.card_revenue = StatCard(self, "Revenue (Paid)", "-", accent="#22C55E")
        self.card_products.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=8)
        self.card_customers.grid(row=1, column=1, sticky="nsew", padx=8, pady=8)
        self.card_orders.grid(row=1, column=2, sticky="nsew", padx=8, pady=8)
        self.card_revenue.grid(row=1, column=3, sticky="nsew", padx=(8, 0), pady=8)

        # --- KPI cards row 2 ---
        self.card_suppliers = StatCard(self, "Suppliers", "-", accent="#06B6D4")
        self.card_low_stock = StatCard(self, "Low Stock Alerts", "-", accent="#EF4444")
        self.card_pending_pay = StatCard(self, "Pending Payments", "-", accent="#EC4899")
        self.card_pending_orders = StatCard(self, "Pending Orders", "-", accent="#A3A3A3")
        self.card_suppliers.grid(row=2, column=0, sticky="nsew", padx=(0, 8), pady=8)
        self.card_low_stock.grid(row=2, column=1, sticky="nsew", padx=8, pady=8)
        self.card_pending_pay.grid(row=2, column=2, sticky="nsew", padx=8, pady=8)
        self.card_pending_orders.grid(row=2, column=3, sticky="nsew", padx=(8, 0), pady=8)

        # --- Recent activity ---
        self.grid_rowconfigure(3, weight=1)
        activity_frame = ctk.CTkFrame(self, fg_color="transparent")
        activity_frame.grid(row=3, column=0, columnspan=4, sticky="nsew", pady=(16, 0))
        activity_frame.grid_columnconfigure((0, 1), weight=1)
        activity_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(activity_frame, text="Recent Orders", font=ctk.CTkFont(size=15, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        ctk.CTkLabel(activity_frame, text="Recent Low Stock Alerts", font=ctk.CTkFont(size=15, weight="bold")).grid(
            row=0, column=1, sticky="w", padx=(16, 0), pady=(0, 6)
        )

        self.orders_table = DataTable(
            activity_frame,
            columns=[("order_id_004", "ID", 50), ("customer_name_004", "Customer", 140),
                     ("status_004", "Status", 90), ("total_amount_004", "Total", 90)],
            height=8,
        )
        self.orders_table.grid(row=1, column=0, sticky="nsew", padx=(0, 8))

        self.alerts_table = DataTable(
            activity_frame,
            columns=[("product_name_004", "Product", 150), ("current_stock_004", "Stock", 60),
                     ("threshold_004", "Threshold", 80)],
            height=8,
        )
        self.alerts_table.grid(row=1, column=1, sticky="nsew", padx=(16, 0))

        self.refresh()

    def refresh(self):
        try:
            if not self.db.is_connected():
                self.db.connect()
            stats = self.db.get_dashboard_stats()
            self.status_label.configure(text="● Connected", text_color="#22C55E")

            self.card_products.set_value(stats["total_products"])
            self.card_customers.set_value(stats["total_customers"])
            self.card_orders.set_value(stats["total_orders"])
            self.card_revenue.set_value(f"${stats['revenue_004']:.2f}")
            self.card_suppliers.set_value(stats["total_suppliers"])
            self.card_low_stock.set_value(stats["low_stock"])
            self.card_pending_pay.set_value(stats["pending_payments"])
            self.card_pending_orders.set_value(stats["pending_orders"])

            for row in stats["recent_orders"]:
                row["total_amount_004"] = f"${float(row['total_amount_004']):.2f}"
            self.orders_table.load(stats["recent_orders"])
            self.alerts_table.load(stats["recent_alerts"])
        except DatabaseError as e:
            self.status_label.configure(text="● Disconnected", text_color="#EF4444")
            self.card_products.set_value("--")
            self.card_customers.set_value("--")
            self.card_orders.set_value("--")
            self.card_revenue.set_value("--")
            self.card_suppliers.set_value("--")
            self.card_low_stock.set_value("--")
            self.card_pending_pay.set_value("--")
            self.card_pending_orders.set_value("--")
            print(f"[Dashboard] connection error: {e}")
