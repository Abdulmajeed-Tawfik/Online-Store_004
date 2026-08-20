-- ============================================================
-- FIX GUI MYSQL USER FOR ONLINE STORE PROJECT 004
-- Database: online_store_004
-- GUI user: store_gui_004
-- Password: Gui@004123
-- ============================================================

-- Run this whole file in MySQL Workbench while connected as root/admin.

CREATE USER IF NOT EXISTS 'store_gui_004'@'localhost'
IDENTIFIED BY 'Gui@004123';

ALTER USER 'store_gui_004'@'localhost'
IDENTIFIED BY 'Gui@004123';

GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE, SHOW VIEW, TRIGGER
ON online_store_004.*
TO 'store_gui_004'@'localhost';

FLUSH PRIVILEGES;

-- Verification
SELECT user AS mysql_user_004, host AS mysql_host_004
FROM mysql.user
WHERE user = 'store_gui_004';

SHOW GRANTS FOR 'store_gui_004'@'localhost';
