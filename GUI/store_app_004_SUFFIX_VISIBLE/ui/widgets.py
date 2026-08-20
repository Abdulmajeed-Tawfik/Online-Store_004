"""
ui/widgets.py
-------------
Reusable widgets shared by every page: stat cards, a sortable/paginated
data table (built on ttk.Treeview, themed to match CustomTkinter), and a
generic modal form dialog used by every CRUD page.
"""

import customtkinter as ctk
from tkinter import ttk
import tkinter as tk
import re


def _visible_field_label(key, fallback=""):
    """Return an explicit GUI label with the student suffix _004.

    Database keys that already end with _004 are shown exactly as stored in
    MySQL. Other result/metadata keys get _004 appended for visual
    consistency in the GUI. Placeholder columns remain blank.
    """
    if key in (None, "", "c0"):
        return fallback
    key_text = str(key)
    return key_text if key_text.endswith("_004") else f"{key_text}_004"


def _visible_filter_label(label):
    """Convert friendly filter captions to snake_case labels ending in _004."""
    text = re.sub(r"[^A-Za-z0-9]+", "_", str(label).strip()).strip("_").lower()
    if not text:
        return str(label)
    return text if text.endswith("_004") else f"{text}_004"


# =========================================================================
# STAT CARD  (used on the Dashboard)
# =========================================================================
class StatCard(ctk.CTkFrame):
    def __init__(self, master, title, value, subtitle="", accent="#3B82F6", **kwargs):
        super().__init__(master, corner_radius=14, fg_color=("gray92", "gray17"), **kwargs)
        self.grid_columnconfigure(0, weight=1)

        bar = ctk.CTkFrame(self, width=6, corner_radius=3, fg_color=accent)
        bar.grid(row=0, column=0, rowspan=3, sticky="nsw", padx=(0, 0), pady=8)

        self.title_label = ctk.CTkLabel(
            self, text=title, font=ctk.CTkFont(size=13, weight="normal"),
            text_color=("gray30", "gray70"), anchor="w"
        )
        self.title_label.grid(row=0, column=1, sticky="w", padx=(14, 16), pady=(14, 0))

        self.value_label = ctk.CTkLabel(
            self, text=str(value), font=ctk.CTkFont(size=26, weight="bold"), anchor="w"
        )
        self.value_label.grid(row=1, column=1, sticky="w", padx=(14, 16))

        self.subtitle_label = ctk.CTkLabel(
            self, text=subtitle, font=ctk.CTkFont(size=11), text_color=("gray40", "gray60"), anchor="w"
        )
        self.subtitle_label.grid(row=2, column=1, sticky="w", padx=(14, 16), pady=(0, 14))

    def set_value(self, value):
        self.value_label.configure(text=str(value))

    def set_subtitle(self, subtitle):
        self.subtitle_label.configure(text=subtitle)


# =========================================================================
# DATA TABLE  (sortable Treeview with an entry-driven search bar)
# =========================================================================
class DataTable(ctk.CTkFrame):
    """
    columns: list of (key, header, width)
    on_row_select: callback(row_dict) fired on single click / selection
    """

    def __init__(self, master, columns, on_row_select=None, height=16, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.columns = columns
        self.on_row_select = on_row_select
        self._data = []          # full row dicts, kept for selection lookup
        self._sort_col = None
        self._sort_reverse = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Custom.Treeview",
            background="#2b2b2b", fieldbackground="#2b2b2b", foreground="white",
            rowheight=28, borderwidth=0, font=("Segoe UI", 11)
        )
        style.configure(
            "Custom.Treeview.Heading",
            background="#1f1f1f", foreground="white", font=("Segoe UI", 11, "bold"),
            relief="flat"
        )
        style.map("Custom.Treeview", background=[("selected", "#3B82F6")])

        keys = [c[0] for c in columns]
        self.tree = ttk.Treeview(
            self, columns=keys, show="headings", style="Custom.Treeview", height=height
        )
        for key, header, width in columns:
            display_header = _visible_field_label(key, header)
            adjusted_width = max(width, min(260, len(display_header) * 9 + 24))
            self.tree.heading(key, text=display_header, command=lambda k=key: self._sort_by(k))
            self.tree.column(key, width=adjusted_width, anchor="w")

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        if self.on_row_select:
            self.tree.bind("<<TreeviewSelect>>", self._handle_select)

    def _handle_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        idx = self.tree.index(sel[0])
        if 0 <= idx < len(self._data):
            self.on_row_select(self._data[idx])

    def _sort_by(self, key):
        if self._sort_col == key:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_col = key
            self._sort_reverse = False
        try:
            self._data.sort(key=lambda r: (r.get(key) is None, r.get(key)), reverse=self._sort_reverse)
        except TypeError:
            self._data.sort(key=lambda r: str(r.get(key)), reverse=self._sort_reverse)
        self._render()

    def load(self, rows: list):
        """rows: list of dicts, keys matching column keys."""
        self._data = list(rows)
        self._render()

    def _render(self):
        self.tree.delete(*self.tree.get_children())
        for row in self._data:
            values = [row.get(c[0], "") for c in self.columns]
            self.tree.insert("", "end", values=values)

    def get_selected(self):
        sel = self.tree.selection()
        if not sel:
            return None
        idx = self.tree.index(sel[0])
        if 0 <= idx < len(self._data):
            return self._data[idx]
        return None

    def clear_selection(self):
        for item in self.tree.selection():
            self.tree.selection_remove(item)


# =========================================================================
# TOOLBAR  (search box + filter dropdowns + action buttons, common to CRUD pages)
# =========================================================================
class Toolbar(ctk.CTkFrame):
    def __init__(self, master, on_search=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_search = on_search
        self.search_var = tk.StringVar()

        self.search_entry = ctk.CTkEntry(
            self, placeholder_text="Search...", width=240, textvariable=self.search_var
        )
        self.search_entry.pack(side="left", padx=(0, 8))
        if self.on_search:
            self.search_entry.bind("<Return>", lambda e: self.on_search())
            search_btn = ctk.CTkButton(self, text="Search", width=80, command=self.on_search)
            search_btn.pack(side="left", padx=(0, 8))

    def add_filter(self, label, values, command):
        ctk.CTkLabel(self, text=_visible_filter_label(label)).pack(side="left", padx=(12, 4))
        combo = ctk.CTkOptionMenu(self, values=values, command=command, width=140)
        combo.pack(side="left")
        return combo

    def add_button(self, text, command, fg_color=None, width=110):
        kwargs = {"width": width}
        if fg_color:
            kwargs["fg_color"] = fg_color
        btn = ctk.CTkButton(self, text=text, command=command, **kwargs)
        btn.pack(side="right", padx=(8, 0))
        return btn

    def get_search_text(self):
        return self.search_var.get().strip()


# =========================================================================
# MODAL FORM DIALOG  (generic Add/Edit form used by every CRUD page)
# =========================================================================
class FormDialog(ctk.CTkToplevel):
    """
    fields: list of dicts, each:
        {"key": "product_name_004", "label": "Product Name", "type": "text"/"number"/
         "dropdown"/"checkbox"/"textarea", "options": [...] (for dropdown),
         "default": value}
    on_submit: callback(values_dict) -> True to close / False to keep open (validation failed)
    """

    def __init__(self, master, title, fields, on_submit, submit_label="Save"):
        super().__init__(master)
        self.title(title)
        self.geometry("460x" + str(min(700, 120 + 58 * len(fields))))
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()

        self.fields = fields
        self.on_submit = on_submit
        self.widgets = {}
        self.error_label = None

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=(20, 0))

        for field in fields:
            row = ctk.CTkFrame(scroll, fg_color="transparent")
            row.pack(fill="x", pady=6)
            display_label = _visible_field_label(field.get("key"), field.get("label", ""))
            ctk.CTkLabel(row, text=display_label, width=180, anchor="w").pack(side="left")

            ftype = field.get("type", "text")
            default = field.get("default", "")

            if ftype == "dropdown":
                var = tk.StringVar(value=str(default) if default else field["options"][0])
                widget = ctk.CTkOptionMenu(row, values=[str(o) for o in field["options"]], variable=var)
                widget.pack(side="left", fill="x", expand=True)
                self.widgets[field["key"]] = ("dropdown", var)
            elif ftype == "checkbox":
                var = tk.BooleanVar(value=bool(default))
                widget = ctk.CTkCheckBox(row, text="", variable=var)
                widget.pack(side="left")
                self.widgets[field["key"]] = ("checkbox", var)
            elif ftype == "textarea":
                widget = ctk.CTkTextbox(row, height=70)
                widget.pack(side="left", fill="x", expand=True)
                if default:
                    widget.insert("1.0", str(default))
                self.widgets[field["key"]] = ("textarea", widget)
            else:
                widget = ctk.CTkEntry(row)
                widget.pack(side="left", fill="x", expand=True)
                if default is not None and default != "":
                    widget.insert(0, str(default))
                self.widgets[field["key"]] = (ftype, widget)

        self.error_label = ctk.CTkLabel(self, text="", text_color="#EF4444")
        self.error_label.pack(pady=(6, 0))

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=16)
        ctk.CTkButton(btn_row, text="Cancel", fg_color="gray40", command=self.destroy).pack(side="right", padx=(8, 0))
        ctk.CTkButton(btn_row, text=submit_label, command=self._submit).pack(side="right")

    def _collect_values(self) -> dict:
        values = {}
        for key, (ftype, widget) in self.widgets.items():
            if ftype == "dropdown":
                values[key] = widget.get()
            elif ftype == "checkbox":
                values[key] = widget.get()
            elif ftype == "textarea":
                values[key] = widget.get("1.0", "end").strip()
            elif ftype == "number":
                text = widget.get().strip()
                try:
                    values[key] = float(text) if text else None
                except ValueError:
                    values[key] = None
            else:
                values[key] = widget.get().strip()
        return values

    def _submit(self):
        values = self._collect_values()
        try:
            ok, message = self.on_submit(values)
        except Exception as e:  # noqa: BLE001 - show any DB error to the user
            ok, message = False, str(e)
        if ok:
            self.destroy()
        else:
            self.error_label.configure(text=message or "Please check the form and try again.")


def confirm_dialog(master, message: str) -> bool:
    """Simple blocking Yes/No confirmation dialog."""
    result = {"value": False}
    win = ctk.CTkToplevel(master)
    win.title("Confirm")
    win.geometry("360x150")
    win.resizable(False, False)
    win.transient(master)
    win.grab_set()

    ctk.CTkLabel(win, text=message, wraplength=320, justify="center").pack(expand=True, padx=20, pady=(20, 10))

    def yes():
        result["value"] = True
        win.destroy()

    def no():
        win.destroy()

    row = ctk.CTkFrame(win, fg_color="transparent")
    row.pack(pady=10)
    ctk.CTkButton(row, text="Cancel", fg_color="gray40", command=no, width=100).pack(side="left", padx=6)
    ctk.CTkButton(row, text="Delete", fg_color="#EF4444", hover_color="#DC2626", command=yes, width=100).pack(side="left", padx=6)

    win.wait_window()
    return result["value"]


def show_message(master, title: str, message: str, kind: str = "info"):
    """Lightweight message popup (info / error)."""
    win = ctk.CTkToplevel(master)
    win.title(title)
    win.geometry("380x160")
    win.resizable(False, False)
    win.transient(master)
    win.grab_set()

    color = "#EF4444" if kind == "error" else "#22C55E"
    ctk.CTkLabel(win, text=title, font=ctk.CTkFont(size=16, weight="bold"), text_color=color).pack(pady=(20, 6))
    ctk.CTkLabel(win, text=message, wraplength=330, justify="center").pack(padx=16, pady=6, expand=True)
    ctk.CTkButton(win, text="OK", width=100, command=win.destroy).pack(pady=16)
