"""
pages/settings.py
------------------
Lets the user edit database connection settings (host/port/user/password/
database) and UI appearance mode, persisted to config.json via
core.config. Includes a "Test Connection" button.
"""

import customtkinter as ctk
from core.config import save_config
from core.db import Database, DatabaseError


class SettingsPage(ctk.CTkFrame):
    def __init__(self, master, app_config, on_reconnect, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.app_config = app_config
        self.on_reconnect = on_reconnect

        ctk.CTkLabel(self, text="Settings", font=ctk.CTkFont(size=24, weight="bold")).pack(
            anchor="w", pady=(0, 20)
        )

        form = ctk.CTkFrame(self, fg_color=("gray92", "gray17"), corner_radius=14)
        form.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(form, text="Database Connection", font=ctk.CTkFont(size=16, weight="bold")).pack(
            anchor="w", padx=20, pady=(18, 10)
        )

        db_cfg = app_config["db"]
        self.host_entry = self._row(form, "Host", db_cfg.get("host", "localhost"))
        self.port_entry = self._row(form, "Port", str(db_cfg.get("port", 3306)))
        self.user_entry = self._row(form, "User", db_cfg.get("user", "root"))
        self.password_entry = self._row(form, "Password", db_cfg.get("password", ""), show="*")
        self.database_entry = self._row(form, "Database", db_cfg.get("database", "online_store_004"))

        self.conn_status = ctk.CTkLabel(form, text="", anchor="w")
        self.conn_status.pack(fill="x", padx=20, pady=(6, 0))

        btn_row = ctk.CTkFrame(form, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=16)
        ctk.CTkButton(btn_row, text="Test Connection", command=self.test_connection, width=150).pack(side="left")
        ctk.CTkButton(btn_row, text="Save & Reconnect", command=self.save_and_reconnect, width=160).pack(
            side="left", padx=(10, 0)
        )

        appearance_form = ctk.CTkFrame(self, fg_color=("gray92", "gray17"), corner_radius=14)
        appearance_form.pack(fill="x")
        ctk.CTkLabel(appearance_form, text="Appearance", font=ctk.CTkFont(size=16, weight="bold")).pack(
            anchor="w", padx=20, pady=(18, 10)
        )
        mode_row = ctk.CTkFrame(appearance_form, fg_color="transparent")
        mode_row.pack(fill="x", padx=20, pady=(0, 18))
        ctk.CTkLabel(mode_row, text="Theme Mode", width=140, anchor="w").pack(side="left")
        self.appearance_menu = ctk.CTkOptionMenu(
            mode_row, values=["System", "Dark", "Light"], command=self._change_appearance
        )
        self.appearance_menu.set(app_config["ui"].get("appearance_mode", "System"))
        self.appearance_menu.pack(side="left")

    def _row(self, parent, label, default, show=None):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=4)
        ctk.CTkLabel(row, text=label, width=140, anchor="w").pack(side="left")
        entry = ctk.CTkEntry(row, show=show)
        entry.insert(0, default)
        entry.pack(side="left", fill="x", expand=True)
        return entry

    def _current_db_config(self):
        try:
            port = int(self.port_entry.get().strip() or 3306)
        except ValueError:
            port = 3306
        return {
            "host": self.host_entry.get().strip(),
            "port": port,
            "user": self.user_entry.get().strip(),
            "password": self.password_entry.get(),
            "database": self.database_entry.get().strip(),
        }

    def test_connection(self):
        cfg = self._current_db_config()
        self.conn_status.configure(text="Testing...", text_color="orange")
        self.update_idletasks()
        ok, message = Database.test_connection(cfg)
        self.conn_status.configure(text=message, text_color="#22C55E" if ok else "#EF4444")

    def save_and_reconnect(self):
        cfg = self._current_db_config()
        self.app_config["db"] = cfg
        save_config(self.app_config)
        self.conn_status.configure(text="Saved. Reconnecting...", text_color="orange")
        self.update_idletasks()
        try:
            self.on_reconnect(cfg)
            self.conn_status.configure(text="Saved and reconnected successfully.", text_color="#22C55E")
        except DatabaseError as e:
            self.conn_status.configure(text=f"Saved, but connection failed: {e}", text_color="#EF4444")

    def _change_appearance(self, mode):
        ctk.set_appearance_mode(mode)
        self.app_config["ui"]["appearance_mode"] = mode
        save_config(self.app_config)
