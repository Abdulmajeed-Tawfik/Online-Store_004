"""
main.py
-------
Entry point for the Online Store Management System desktop application.

Run with:  python main.py
Requires:  pip install -r requirements.txt
Then edit config.json (or use the in-app Settings page) to point at your
MySQL server hosting the online_store_004 database.
"""

import customtkinter as ctk

from core.config import load_config, save_config
from core.db import Database, DatabaseError

from pages.dashboard import DashboardPage
from pages.products import ProductsPage
from pages.customers import CustomersPage
from pages.suppliers import SuppliersPage
from pages.orders import OrdersPage
from pages.inventory import InventoryPage
from pages.payments import PaymentsPage
from pages.reports import ReportsPage
from pages.query_explorer import QueryExplorerPage
from pages.administration import AdministrationPage
from pages.settings import SettingsPage
from pages.about import AboutPage


NAV_ITEMS = [
    ("Dashboard", "🏠"),
    ("Products", "📦"),
    ("Customers", "👤"),
    ("Suppliers", "🚚"),
    ("Orders", "🧾"),
    ("Inventory", "📊"),
    ("Payments", "💳"),
    ("Reports", "📈"),
    ("Query Explorer", "🔍"),
    ("Administration", "🛠"),
    ("Settings", "⚙"),
    ("About", "ℹ"),
]


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.app_config = load_config()
        ctk.set_appearance_mode(self.app_config["ui"].get("appearance_mode", "System"))
        ctk.set_default_color_theme(self.app_config["ui"].get("color_theme", "blue"))

        self.title("Online Store Management System - 004")
        self.geometry("1280x800")
        self.minsize(1080, 680)

        self.db = Database(self.app_config["db"])
        try:
            self.db.connect()
        except DatabaseError as e:
            print(f"[Startup] Could not connect to database: {e}")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.pages = {}
        self.current_page = None
        self._instantiate_pages()
        self.show_page("Dashboard")

    # ------------------------------------------------------------------
    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_rowconfigure(len(NAV_ITEMS) + 2, weight=1)

        ctk.CTkLabel(
            sidebar, text="🛒 Online Store 004", font=ctk.CTkFont(size=20, weight="bold")
        ).grid(row=0, column=0, padx=24, pady=(28, 4), sticky="w")
        ctk.CTkLabel(
            sidebar, text="Management System", font=ctk.CTkFont(size=12),
            text_color=("gray30", "gray70")
        ).grid(row=1, column=0, padx=24, pady=(0, 24), sticky="w")

        self.nav_buttons = {}
        for i, (name, icon) in enumerate(NAV_ITEMS, start=2):
            btn = ctk.CTkButton(
                sidebar, text=f"  {icon}   {name}", anchor="w", fg_color="transparent",
                text_color=("gray10", "gray90"), hover_color=("gray80", "gray25"),
                font=ctk.CTkFont(size=14), height=38, corner_radius=8,
                command=lambda n=name: self.show_page(n),
            )
            btn.grid(row=i, column=0, padx=14, pady=3, sticky="ew")
            self.nav_buttons[name] = btn

        sidebar.grid_columnconfigure(0, weight=1)

    def _instantiate_pages(self):
        self.pages["Dashboard"] = DashboardPage(self.content, self.db)
        self.pages["Products"] = ProductsPage(self.content, self.db)
        self.pages["Customers"] = CustomersPage(self.content, self.db)
        self.pages["Suppliers"] = SuppliersPage(self.content, self.db)
        self.pages["Orders"] = OrdersPage(self.content, self.db)
        self.pages["Inventory"] = InventoryPage(self.content, self.db)
        self.pages["Payments"] = PaymentsPage(self.content, self.db)
        self.pages["Reports"] = ReportsPage(self.content, self.db)
        self.pages["Query Explorer"] = QueryExplorerPage(self.content, self.db)
        self.pages["Administration"] = AdministrationPage(self.content, self.db)
        self.pages["Settings"] = SettingsPage(self.content, self.app_config, self.reconnect)
        self.pages["About"] = AboutPage(self.content)

        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

    def reconnect(self, new_db_config: dict):
        self.db.disconnect()
        self.db.config = new_db_config
        self.db.connect()  # raises DatabaseError if it fails; caller handles the message

    # ------------------------------------------------------------------
    def show_page(self, name):
        for n, btn in self.nav_buttons.items():
            btn.configure(fg_color="#3B82F6" if n == name else "transparent")

        page = self.pages[name]
        page.tkraise()
        if hasattr(page, "refresh"):
            page.refresh()
        self.current_page = name

    def on_closing(self):
        self.db.disconnect()
        self.destroy()


if __name__ == "__main__":
    app = App()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
