ONLINE STORE 004 - GUI CONNECTION STEPS
=======================================

1. Open MySQL Workbench using an administrator/root connection.
2. Run database_setup/online_store_db_004_ALL_COLUMNS_SUFFIXED.sql from the first line.
   This creates online_store_004 and all _004 tables, columns, views, indexes and triggers.
3. Run database_setup/create_gui_user_004.sql.
   This creates the dedicated GUI account:
       User: store_gui_004
       Password: Gui@004123
       Database: online_store_004
4. Open Command Prompt in this GUI folder.
5. Install dependencies:
       pip install -r requirements.txt
6. Start the GUI:
       python main.py
7. The supplied config.json is already set to:
       Host: localhost
       Port: 3306
       User: store_gui_004
       Password: Gui@004123
       Database: online_store_004
8. If connection details differ, open Settings inside the GUI, edit them, click Test Connection, then Save & Reconnect.

IMPORTANT
---------
The GUI code has been updated to use the suffixed database columns, for example:
product_id_004, product_name_004, customer_id_004, order_id_004,
stock_quantity_004, payment_status_004, etc.
