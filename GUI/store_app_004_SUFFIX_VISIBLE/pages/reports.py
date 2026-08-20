"""
pages/reports.py
-----------------
Reporting page: exposes the three existing views verbatim
(vw_cashier_product_info_004, vw_product_sales_stats_004,
vw_member_discount_products_004) plus a couple of aggregate reports
(revenue_004 by supplier, top customers, monthly sales trend, orders by
status_004) with a small chart alongside the table.
"""

import customtkinter as ctk
from ui.widgets import DataTable, show_message
from core.db import DatabaseError

import matplotlib
matplotlib.use("Agg")  # placeholder backend, swapped to TkAgg canvas below
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


REPORTS = [
    "Cashier Product Info (view)",
    "Product Sales Stats (view)",
    "Member Discount Products (view)",
    "Revenue by Supplier",
    "Top Customers",
    "Monthly Sales Trend",
    "Orders by Status",
]


class ReportsPage(ctk.CTkFrame):
    def __init__(self, master, db, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.db = db
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(self, text="Reports", font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 12)
        )

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(toolbar, text="Report:").pack(side="left", padx=(0, 8))
        self.report_var = ctk.CTkOptionMenu(toolbar, values=REPORTS, command=lambda v: self.load_report())
        self.report_var.pack(side="left")
        ctk.CTkButton(toolbar, text="↻ Refresh", width=100, command=self.load_report).pack(side="left", padx=(8, 0))

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=2, column=0, sticky="nsew")
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_columnconfigure(1, weight=1)
        self.body.grid_rowconfigure(0, weight=1)

        self.table = DataTable(self.body, columns=[("c0", " ", 100)], height=18)
        self.table.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        self.chart_frame = ctk.CTkFrame(self.body, fg_color=("gray92", "gray17"), corner_radius=12)
        self.chart_frame.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.canvas = None

        self.load_report()

    def _set_columns(self, columns):
        # Rebuild the table with the correct columns for this report
        self.table.destroy()
        self.table = DataTable(self.body, columns=columns, height=18)
        self.table.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

    def _draw_chart(self, labels, values, title, chart_type="bar"):
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        fig = Figure(figsize=(4.6, 4.2), dpi=100)
        ax = fig.add_subplot(111)
        fig.patch.set_alpha(0)
        ax.set_facecolor("none")

        if chart_type == "line":
            ax.plot(labels, values, marker="o", color="#3B82F6")
        elif chart_type == "pie":
            ax.pie(values, labels=labels, autopct="%1.0f%%")
        else:
            ax.bar(labels, values, color="#3B82F6")

        ax.set_title(title, fontsize=11, color="white")
        ax.tick_params(axis="x", labelrotation=35, labelsize=8, colors="white")
        ax.tick_params(axis="y", labelsize=8, colors="white")
        for spine in ax.spines.values():
            spine.set_color("gray")
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
        self.canvas = canvas

    def load_report(self):
        report = self.report_var.get()
        try:
            if report == "Cashier Product Info (view)":
                rows = self.db.get_view_cashier_product_info()
                self._set_columns([("product_name_004", "Product", 150), ("category_004", "Category", 100),
                                    ("sale_price_004", "Price", 80), ("stock_quantity_004", "Stock", 70)])
                self.table.load(rows)
                self._draw_chart([r["product_name_004"][:10] for r in rows[:8]],
                                  [float(r["stock_quantity_004"]) for r in rows[:8]], "Stock by Product")

            elif report == "Product Sales Stats (view)":
                rows = self.db.get_view_product_sales_stats()
                self._set_columns([("product_name_004", "Product", 150), ("total_units_sold_004", "Units Sold", 90),
                                    ("total_sales_amount_004", "Revenue", 100)])
                self.table.load(rows)
                self._draw_chart([r["product_name_004"][:10] for r in rows[:8]],
                                  [float(r["total_sales_amount_004"]) for r in rows[:8]], "Revenue by Product")

            elif report == "Member Discount Products (view)":
                rows = self.db.get_view_member_discount_products()
                self._set_columns([("product_name_004", "Product", 140), ("sale_price_004", "Price", 70),
                                    ("member_discount_004", "Discount", 70), ("member_price_004", "Member Price", 90),
                                    ("stock_quantity_004", "Stock", 60)])
                self.table.load(rows)
                self._draw_chart([r["product_name_004"][:10] for r in rows[:8]],
                                  [float(r["member_price_004"]) for r in rows[:8]], "Member Price by Product")

            elif report == "Revenue by Supplier":
                rows = self.db.get_revenue_by_supplier()
                self._set_columns([("supplier_name_004", "Supplier", 170), ("revenue_generated_004", "Revenue", 100)])
                self.table.load(rows)
                self._draw_chart([r["supplier_name_004"][:10] for r in rows],
                                  [float(r["revenue_generated_004"]) for r in rows], "Revenue by Supplier")

            elif report == "Top Customers":
                rows = self.db.get_top_customers()
                self._set_columns([("customer_name_004", "Customer", 150), ("total_spent_004", "Total Spent", 100),
                                    ("num_orders_004", "Orders", 70)])
                self.table.load(rows)
                self._draw_chart([r["customer_name_004"][:10] for r in rows],
                                  [float(r["total_spent_004"]) for r in rows], "Top Customers by Spend")

            elif report == "Monthly Sales Trend":
                rows = self.db.get_monthly_sales_trend()
                self._set_columns([("month_004", "Month", 90), ("revenue_004", "Revenue", 100), ("num_orders_004", "Orders", 70)])
                self.table.load(rows)
                self._draw_chart([r["month_004"] for r in rows], [float(r["revenue_004"]) for r in rows],
                                  "Monthly Revenue Trend", chart_type="line")

            elif report == "Orders by Status":
                rows = self.db.get_orders_by_status()
                self._set_columns([("status_004", "Status", 120), ("c", "Count", 70)])
                self.table.load(rows)
                self._draw_chart([r["status_004"] for r in rows], [float(r["c"]) for r in rows],
                                  "Orders by Status", chart_type="pie")
        except DatabaseError as e:
            show_message(self, "Database Error", str(e), kind="error")
