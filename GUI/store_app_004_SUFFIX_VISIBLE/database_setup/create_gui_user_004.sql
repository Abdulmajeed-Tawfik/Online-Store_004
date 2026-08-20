-- =========================================================
-- File: create_gui_user_004.sql
-- Purpose: Create a dedicated MySQL user for the Python GUI
-- Database: online_store_004
-- =========================================================

CREATE USER IF NOT EXISTS 'store_gui_004'@'localhost'
IDENTIFIED BY 'Gui@004123';

ALTER USER 'store_gui_004'@'localhost'
IDENTIFIED BY 'Gui@004123';

GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE, SHOW VIEW, TRIGGER
ON online_store_004.*
TO 'store_gui_004'@'localhost';

FLUSH PRIVILEGES;

SELECT user AS mysql_user_004, host AS mysql_host_004
FROM mysql.user
WHERE user = 'store_gui_004';
