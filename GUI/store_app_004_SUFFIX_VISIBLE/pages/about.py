"""
pages/about.py
---------------
Static "About" page summarizing the project for a presentation/demo:
tech stack, schema overview, and object counts (tables/views/triggers).
"""

import customtkinter as ctk

SCHEMA_SUMMARY = """
Database: online_store_004  (MySQL)

Tables (9):
  suppliers_004, products_004, customers_004, orders_004,
  order_items_004, payments_004, inventory_004,
  points_records_004, low_stock_alerts_004

Views (3):
  vw_cashier_product_info_004      – quick product lookup at checkout
  vw_product_sales_stats_004       – revenue_004 & units sold per product
  vw_member_discount_products_004  – active member discounts in stock

Triggers (2):
  trg_low_stock_warning_004   – AFTER INSERT ON order_items_004
                                 (deducts stock, logs low-stock alerts)
  trg_calc_member_points_004  – BEFORE UPDATE ON orders_004
                                 (awards member points on completion)

Indexes (5): customer lookups, product line-item lookups, product
status_004 filtering, payment-by-order lookups, and customer email_004 lookup.

Relationships:
  suppliers 1—N products · customers 1—N orders · orders 1—N order_items
  products 1—N order_items (M:N bridge orders↔products) · orders 1—1 payments
  products 1—1 inventory · customers/orders 1—N points_records
  products 1—N low_stock_alerts
"""


class AboutPage(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        ctk.CTkLabel(self, text="About This Application", font=ctk.CTkFont(size=24, weight="bold")).pack(
            anchor="w", pady=(0, 16)
        )

        card = ctk.CTkFrame(self, fg_color=("gray92", "gray17"), corner_radius=14)
        card.pack(fill="both", expand=True)

        ctk.CTkLabel(
            card,
            text="Online Store Management System",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(anchor="w", padx=24, pady=(24, 4))

        ctk.CTkLabel(
            card,
            text="A desktop GUI built with Python + CustomTkinter, connecting live to an\n"
                 "existing MySQL database via mysql-connector-python. Built as a database\n"
                 "systems course project to demonstrate schema design, triggers, views,\n"
                 "indexing, and full CRUD workflows through a real application.",
            justify="left", anchor="w",
        ).pack(anchor="w", padx=24, pady=(0, 16))

        ctk.CTkLabel(card, text="Tech Stack", font=ctk.CTkFont(size=15, weight="bold")).pack(
            anchor="w", padx=24, pady=(4, 4)
        )
        ctk.CTkLabel(
            card,
            text="• GUI:      CustomTkinter (Python)\n"
                 "• Database: MySQL 8+\n"
                 "• Driver:   mysql-connector-python\n"
                 "• Charts:   Matplotlib (embedded via FigureCanvasTkAgg)",
            justify="left", anchor="w",
        ).pack(anchor="w", padx=24, pady=(0, 16))

        ctk.CTkLabel(card, text="Schema Overview", font=ctk.CTkFont(size=15, weight="bold")).pack(
            anchor="w", padx=24, pady=(4, 4)
        )
        text_box = ctk.CTkTextbox(card, height=280, font=ctk.CTkFont(family="Consolas", size=12))
        text_box.pack(fill="both", expand=True, padx=24, pady=(0, 24))
        text_box.insert("1.0", SCHEMA_SUMMARY.strip())
        text_box.configure(state="disabled")
