# Online Store Management System 004 — Desktop GUI

A professional desktop application built with **Python + CustomTkinter** that
connects directly to your existing `online_store_004` MySQL database. It does
**not** modify your schema — it only reads/writes rows and lets your existing
triggers (`trg_low_stock_warning_004`, `trg_calc_member_points_004`) do their job.

## 1. Setup

```bash
# from inside the store_app folder
pip install -r requirements.txt
```

Make sure your MySQL server is running and the `online_store_004` schema has
already been created from your `.sql` script.

## 2. Configure the connection

Edit `config.json` (created automatically on first run) with your credentials,
or just run the app and use the **Settings** page — it has a "Test Connection"
button and a "Save & Reconnect" button, no file editing required.

```json
{
  "db": {
    "host": "localhost",
    "port": 3306,
    "user": "store_gui_004",
    "password": "Gui@004123",
    "database": "online_store_004"
  }
}
```

## 3. Run

```bash
python main.py
```

## 4. What's inside

| Page             | What it does                                                                 |
|------------------|-------------------------------------------------------------------------------|
| Dashboard        | Live KPI cards (products, customers, orders, revenue, low stock, etc.), recent orders, recent alerts, connection status, Refresh button |
| Products         | Full CRUD on `products_004` (+ auto-creates the matching `inventory_004` row) |
| Customers        | Full CRUD on `customers_004`                                                 |
| Suppliers        | Full CRUD on `suppliers_004`                                                 |
| Orders           | Create multi-item orders, view line items, change status (fires the points trigger), delete |
| Inventory        | View stock levels, restock, edit reorder thresholds                          |
| Payments         | Record and update payments per order                                         |
| Reports          | The 3 built-in views + revenue-by-supplier, top customers, monthly trend, orders-by-status — each with a chart |
| Query Explorer   | Run any SQL directly, with one-click sample queries from your project's script |
| Administration   | Live introspection of tables / views / triggers / indexes / foreign keys, plus the trigger-fed audit logs (`points_records_004`, `low_stock_alerts_004`) |
| Settings         | Edit DB connection + light/dark theme                                        |
| About            | Project & schema summary for presentations                                   |

## 5. Project structure

```
store_app/
├── main.py                 # entry point, sidebar navigation
├── config.json              # DB connection + UI settings (auto-created)
├── requirements.txt
├── core/
│   ├── config.py             # load/save config.json
│   └── db.py                 # ALL SQL lives here (one class, one source of truth)
├── ui/
│   └── widgets.py             # StatCard, DataTable, Toolbar, FormDialog, dialogs
└── pages/
    ├── dashboard.py, products.py, customers.py, suppliers.py,
    ├── orders.py, inventory.py, payments.py, reports.py,
    ├── query_explorer.py, administration.py, settings.py, about.py
```

## 6. Notes for your presentation

- Every write in the app goes through your real schema, so demoing "add an
  order" live will visibly deduct stock and — if you mark it Completed — award
  member points, both via your own triggers, not application code.
- The Reports page queries your 3 views (`vw_cashier_product_info_004`,
  `vw_product_sales_stats_004`, `vw_member_discount_products_004`) directly by name.
- The Administration page reads `information_schema` live, so it will always
  reflect the real trigger/index/view definitions in your database.


## 7. Suffix consistency

This corrected GUI version is synchronized with the database schema in which every project column name ends in `_004`. All SQL statements, joins, CRUD operations, table columns, report keys, and trigger-related queries in the GUI use the suffixed column names.
