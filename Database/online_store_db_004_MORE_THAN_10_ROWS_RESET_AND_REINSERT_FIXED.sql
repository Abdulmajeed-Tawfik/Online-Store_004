-- =====================================================================
-- ONLINE STORE DATABASE PROJECT
-- Student ID suffix: 004  (database objects AND every project column end in _004)
-- Target: MySQL
-- =====================================================================
-- HOW TO RUN:
-- 1. Open MySQL Workbench (or command line client).
-- 2. Run this whole script from the beginning.
-- 3. The script drops and recreates online_store_004 automatically.
-- 4. All _004 objects are therefore created inside online_store_004.
-- =====================================================================

-- =====================================================================
-- DATABASE SETUP
-- =====================================================================
-- WARNING: This removes the previous online_store_004 database and rebuilds it.
DROP DATABASE IF EXISTS online_store_004;

CREATE DATABASE online_store_004
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE online_store_004;
SET NAMES utf8mb4;

-- Confirm that the correct database is active.
SELECT DATABASE() AS active_database_004;

-- =====================================================================
-- 0. CLEAN START (safe to re-run)
-- =====================================================================
SET FOREIGN_KEY_CHECKS = 0;
DROP VIEW IF EXISTS vw_cashier_product_info_004;
DROP VIEW IF EXISTS vw_product_sales_stats_004;
DROP VIEW IF EXISTS vw_member_discount_products_004;
DROP TRIGGER IF EXISTS trg_low_stock_warning_004;
DROP TRIGGER IF EXISTS trg_calc_member_points_004;
DROP TABLE IF EXISTS low_stock_alerts_004;
DROP TABLE IF EXISTS points_records_004;
DROP TABLE IF EXISTS payments_004;
DROP TABLE IF EXISTS order_items_004;
DROP TABLE IF EXISTS orders_004;
DROP TABLE IF EXISTS inventory_004;
DROP TABLE IF EXISTS products_004;
DROP TABLE IF EXISTS customers_004;
DROP TABLE IF EXISTS suppliers_004;

SET FOREIGN_KEY_CHECKS = 1;


-- =====================================================================
-- 1. TABLES  (DDL)
-- =====================================================================

-- Suppliers provide products (1 supplier : N products)
CREATE TABLE suppliers_004 (
    supplier_id_004     INT AUTO_INCREMENT PRIMARY KEY,
    supplier_name_004   VARCHAR(100)  NOT NULL,
    contact_person_004  VARCHAR(100),
    phone_004           VARCHAR(20),
    email_004           VARCHAR(100)  UNIQUE,
    address_004         VARCHAR(255)
);

-- Products catalog
CREATE TABLE products_004 (
    product_id_004       INT AUTO_INCREMENT PRIMARY KEY,
    product_name_004     VARCHAR(100)    NOT NULL,
    category_004         VARCHAR(50),
    description_004      VARCHAR(500),
    purchase_price_004   DECIMAL(10,2)   NOT NULL CHECK (purchase_price_004 >= 0),
    sale_price_004       DECIMAL(10,2)   NOT NULL CHECK (sale_price_004 >= 0),
    member_discount_004  DECIMAL(4,2)    DEFAULT 0.00,      -- e.g. 0.10 = 10% off
    status_004           ENUM('Available','Unavailable') NOT NULL DEFAULT 'Available',
    supplier_id_004      INT,
    created_at_004       DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_product_supplier_004
        FOREIGN KEY (supplier_id_004) REFERENCES suppliers_004(supplier_id_004)
        ON DELETE SET NULL
);

-- Customers (members earn points)
CREATE TABLE customers_004 (
    customer_id_004     INT AUTO_INCREMENT PRIMARY KEY,
    customer_name_004   VARCHAR(100)  NOT NULL,
    email_004           VARCHAR(100)  NOT NULL UNIQUE,
    phone_004           VARCHAR(20),
    address_004         VARCHAR(255),
    is_member_004       BOOLEAN       DEFAULT TRUE,
    total_points_004    INT           DEFAULT 0,
    created_at_004      DATETIME      DEFAULT CURRENT_TIMESTAMP
);

-- Orders placed by customers (1 customer : N orders)
CREATE TABLE orders_004 (
    order_id_004        INT AUTO_INCREMENT PRIMARY KEY,
    customer_id_004     INT NOT NULL,
    order_date_004      DATETIME DEFAULT CURRENT_TIMESTAMP,
    status_004          ENUM('Pending','Processing','Completed','Cancelled') NOT NULL DEFAULT 'Pending',
    total_amount_004    DECIMAL(10,2) NOT NULL DEFAULT 0,
    points_awarded_004  BOOLEAN DEFAULT FALSE,   -- prevents duplicate point calculation
    CONSTRAINT fk_order_customer_004
        FOREIGN KEY (customer_id_004) REFERENCES customers_004(customer_id_004)
        ON DELETE CASCADE
);

-- Order line items: the M:N bridge between Orders and Products
CREATE TABLE order_items_004 (
    order_item_id_004   INT AUTO_INCREMENT PRIMARY KEY,
    order_id_004        INT NOT NULL,
    product_id_004      INT NOT NULL,
    quantity_004        INT NOT NULL CHECK (quantity_004 > 0),
    unit_price_004      DECIMAL(10,2) NOT NULL,
    subtotal_004        DECIMAL(10,2) GENERATED ALWAYS AS (quantity_004 * unit_price_004) STORED,
    CONSTRAINT fk_orderitem_order_004
        FOREIGN KEY (order_id_004) REFERENCES orders_004(order_id_004)
        ON DELETE CASCADE,
    CONSTRAINT fk_orderitem_product_004
        FOREIGN KEY (product_id_004) REFERENCES products_004(product_id_004)
);

-- Payments: 1:1 with Orders
CREATE TABLE payments_004 (
    payment_id_004      INT AUTO_INCREMENT PRIMARY KEY,
    order_id_004        INT NOT NULL UNIQUE,
    payment_date_004    DATETIME DEFAULT CURRENT_TIMESTAMP,
    amount_004          DECIMAL(10,2) NOT NULL,
    payment_method_004  ENUM('Cash','CreditCard','DebitCard','MobilePay') NOT NULL,
    payment_status_004  ENUM('Pending','Paid','Refunded') NOT NULL DEFAULT 'Pending',
    CONSTRAINT fk_payment_order_004
        FOREIGN KEY (order_id_004) REFERENCES orders_004(order_id_004)
        ON DELETE CASCADE
);

-- Inventory: 1:1 with Products
CREATE TABLE inventory_004 (
    inventory_id_004       INT AUTO_INCREMENT PRIMARY KEY,
    product_id_004         INT NOT NULL UNIQUE,
    stock_quantity_004      INT NOT NULL DEFAULT 0,
    reorder_threshold_004   INT NOT NULL DEFAULT 10,
    last_restock_date_004   DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_inventory_product_004
        FOREIGN KEY (product_id_004) REFERENCES products_004(product_id_004)
        ON DELETE CASCADE
);

-- Points records: history log created by the trigger
CREATE TABLE points_records_004 (
    record_id_004       INT AUTO_INCREMENT PRIMARY KEY,
    customer_id_004     INT NOT NULL,
    order_id_004        INT NOT NULL,
    points_earned_004   INT NOT NULL,
    record_date_004     DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_points_customer_004
        FOREIGN KEY (customer_id_004) REFERENCES customers_004(customer_id_004),
    CONSTRAINT fk_points_order_004
        FOREIGN KEY (order_id_004) REFERENCES orders_004(order_id_004)
);

-- Low stock alerts: history log created by the trigger
CREATE TABLE low_stock_alerts_004 (
    alert_id_004        INT AUTO_INCREMENT PRIMARY KEY,
    product_id_004      INT NOT NULL,
    alert_date_004      DATETIME DEFAULT CURRENT_TIMESTAMP,
    current_stock_004   INT NOT NULL,
    threshold_004       INT NOT NULL,
    message_004         VARCHAR(255),
    CONSTRAINT fk_alert_product_004
        FOREIGN KEY (product_id_004) REFERENCES products_004(product_id_004)
);


-- =====================================================================
-- 2. INDEXES  (at least 4 required)
-- =====================================================================
-- Speeds up "find all orders for a customer" (very common lookup)
CREATE INDEX idx_orders_customer_004 ON orders_004(customer_id_004);

-- Speeds up "find all line items for a product" (used in sales stats view)
CREATE INDEX idx_orderitems_product_004 ON order_items_004(product_id_004);

-- Speeds up filtering the catalog by availability (cashier & member views)
CREATE INDEX idx_products_status_004 ON products_004(status_004);

-- Speeds up filtering orders by status_004
CREATE INDEX idx_orders_status_004 ON orders_004(status_004);

-- Speeds up sorting/filtering orders by date
CREATE INDEX idx_orders_date_004 ON orders_004(order_date_004);

-- Note:
-- payments_004.order_id_004 is already UNIQUE, so MySQL automatically creates an index.
-- customers_004.email_004 is already UNIQUE, so MySQL automatically creates an index.
-- Creating extra indexes on those same single columns would be redundant.


-- =====================================================================
-- 3. VIEWS  (at least 3 required)
-- =====================================================================

-- 3.1 Cashier-Facing View: quick product lookup during checkout
CREATE VIEW vw_cashier_product_info_004 AS
SELECT
    p.product_id_004,
    p.product_name_004,
    p.category_004,
    p.sale_price_004,
    i.stock_quantity_004
FROM products_004 p
JOIN inventory_004 i ON p.product_id_004 = i.product_id_004
WHERE p.status_004 = 'Available';

-- 3.2 Management-Facing View: sales stats per product, sorted by revenue desc
CREATE VIEW vw_product_sales_stats_004 AS
SELECT
    p.product_id_004,
    p.product_name_004,
    SUM(oi.quantity_004)                AS total_units_sold_004,
    SUM(oi.subtotal_004)                AS total_sales_amount_004
FROM products_004 p
JOIN order_items_004 oi ON p.product_id_004 = oi.product_id_004
JOIN orders_004 o        ON oi.order_id_004 = o.order_id_004
WHERE o.status_004 = 'Completed'
GROUP BY p.product_id_004, p.product_name_004
ORDER BY total_sales_amount_004 DESC;

-- 3.3 Member-Facing View: products with an active member discount
CREATE VIEW vw_member_discount_products_004 AS
SELECT
    p.product_id_004,
    p.product_name_004,
    p.category_004,
    p.sale_price_004,
    p.member_discount_004,
    ROUND(p.sale_price_004 * (1 - p.member_discount_004), 2) AS member_price_004,
    i.stock_quantity_004
FROM products_004 p
JOIN inventory_004 i ON p.product_id_004 = i.product_id_004
WHERE p.status_004 = 'Available'
  AND p.member_discount_004 > 0
  AND i.stock_quantity_004 > 0;


-- =====================================================================
-- 4. TRIGGERS  (at least 2 required)
-- =====================================================================

DELIMITER $$

-- 4.1 Low Stock Warning
-- Fires whenever a line item is added to an order (a purchase happens).
-- Deducts stock, and logs an alert if stock drops below the threshold_004.
CREATE TRIGGER trg_low_stock_warning_004
AFTER INSERT ON order_items_004
FOR EACH ROW
BEGIN
    DECLARE v_stock INT;
    DECLARE v_threshold INT;
    DECLARE v_inventory_count INT DEFAULT 0;

    SELECT COUNT(*)
      INTO v_inventory_count
    FROM inventory_004
    WHERE product_id_004 = NEW.product_id_004;

    IF v_inventory_count = 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Cannot add order item: inventory record is missing for this product.';
    END IF;

    SELECT stock_quantity_004, reorder_threshold_004
      INTO v_stock, v_threshold
    FROM inventory_004
    WHERE product_id_004 = NEW.product_id_004;

    IF v_stock < NEW.quantity_004 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Cannot add order item: insufficient stock.';
    END IF;

    UPDATE inventory_004
    SET stock_quantity_004 = stock_quantity_004 - NEW.quantity_004
    WHERE product_id_004 = NEW.product_id_004;

    SET v_stock = v_stock - NEW.quantity_004;

    IF v_stock < v_threshold THEN
        INSERT INTO low_stock_alerts_004(product_id_004, current_stock_004, threshold_004, message_004)
        VALUES (
            NEW.product_id_004,
            v_stock,
            v_threshold,
            CONCAT(
                'Warning: stock for product ',
                NEW.product_id_004,
                ' is below threshold_004 (',
                v_stock,
                '/',
                v_threshold,
                ')'
            )
        );
    END IF;
END$$

-- 4.2 Automatically Calculate Member Points
-- Fires when an order's status_004 is updated. If it just became 'Completed'
-- (and points were not already given), award points and log the record.
CREATE TRIGGER trg_calc_member_points_004
BEFORE UPDATE ON orders_004
FOR EACH ROW
BEGIN
    DECLARE v_points INT;
    DECLARE v_points_rate DECIMAL(5,2) DEFAULT 1.00;   -- 1 point per 1 currency unit

    IF NEW.status_004 = 'Completed' AND OLD.status_004 <> 'Completed' AND NEW.points_awarded_004 = FALSE THEN
        SET v_points = FLOOR(NEW.total_amount_004 * v_points_rate);

        UPDATE customers_004
        SET total_points_004 = total_points_004 + v_points
        WHERE customer_id_004 = NEW.customer_id_004;

        INSERT INTO points_records_004(customer_id_004, order_id_004, points_earned_004)
        VALUES (NEW.customer_id_004, NEW.order_id_004, v_points);

        -- mark this order as processed so it can never earn points twice
        SET NEW.points_awarded_004 = TRUE;
    END IF;
END$$

DELIMITER ;



-- =====================================================================
-- 4.5 DELETE OLD DATA BEFORE REINSERTING SAMPLE DATA
-- =====================================================================
-- This section lets you safely rerun only the data-loading part of the script.
-- It removes all existing rows, resets AUTO_INCREMENT values, and preserves
-- the database structure, views, triggers, indexes, and constraints.

USE online_store_004;

SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE low_stock_alerts_004;
TRUNCATE TABLE points_records_004;
TRUNCATE TABLE payments_004;
TRUNCATE TABLE order_items_004;
TRUNCATE TABLE orders_004;
TRUNCATE TABLE inventory_004;
TRUNCATE TABLE products_004;
TRUNCATE TABLE customers_004;
TRUNCATE TABLE suppliers_004;

SET FOREIGN_KEY_CHECKS = 1;

-- =====================================================================
-- 5. SAMPLE DATA
-- More than 10 rows are created in every base table.
-- Trigger-generated tables also receive more than 10 rows.
-- =====================================================================

-- 12 suppliers
INSERT INTO suppliers_004
(supplier_name_004, contact_person_004, phone_004, email_004, address_004)
VALUES
('Sunrise Electronics', 'Amy Chen', '555-0101', 'amy@sunrise.com', '12 Market St'),
('Green Valley Foods', 'Ben Lopez', '555-0102', 'ben@greenvalley.com', '88 Farm Rd'),
('Urban Apparel Co.', 'Cara Kim', '555-0103', 'cara@urbanapparel.com', '5 Fashion Ave'),
('TechSource Global', 'Daniel Park', '555-0104', 'daniel@techsource.com', '42 Silicon Blvd'),
('HomeComfort Supply', 'Emma Davis', '555-0105', 'emma@homecomfort.com', '19 Home Lane'),
('FitLife Sports', 'Faris Ahmed', '555-0106', 'faris@fitlife.com', '77 Stadium Rd'),
('OfficePro Supplies', 'Grace Miller', '555-0107', 'grace@officepro.com', '11 Business Park'),
('FreshMart Wholesale', 'Hassan Ali', '555-0108', 'hassan@freshmart.com', '63 Green Way'),
('DigitalHub Distribution', 'Ivy Zhang', '555-0109', 'ivy@digitalhub.com', '28 Tech Plaza'),
('EcoLiving Products', 'Jack Wilson', '555-0110', 'jack@ecoliving.com', '90 Eco Street'),
('SmartGear Trading', 'Karen Brown', '555-0111', 'karen@smartgear.com', '31 Device Rd'),
('Prime Wholesale', 'Leo Martin', '555-0112', 'leo@primewholesale.com', '14 Commerce Ave');

-- 15 products
INSERT INTO products_004
(product_name_004, category_004, description_004, purchase_price_004, sale_price_004,
 member_discount_004, status_004, supplier_id_004)
VALUES
('Wireless Mouse', 'Electronics', 'Ergonomic 2.4GHz wireless mouse', 8.00, 19.99, 0.10, 'Available', 1),
('Bluetooth Headphones', 'Electronics', 'Over-ear noise cancelling headphones', 35.00, 79.99, 0.15, 'Available', 4),
('Organic Coffee Beans', 'Food', '1kg medium roast coffee beans', 6.00, 14.99, 0.05, 'Available', 2),
('Cotton T-Shirt', 'Apparel', 'Unisex cotton T-shirt', 4.00, 12.99, 0.00, 'Available', 3),
('Yoga Mat', 'Sports', 'Non-slip 6mm yoga mat', 7.00, 22.99, 0.10, 'Available', 6),
('Desk Lamp', 'Home', 'LED adjustable desk lamp', 9.00, 24.99, 0.00, 'Available', 5),
('Mechanical Keyboard', 'Electronics', 'RGB mechanical keyboard', 25.00, 59.99, 0.10, 'Available', 9),
('USB-C Hub', 'Electronics', 'Multi-port USB-C hub', 15.00, 34.99, 0.05, 'Available', 4),
('1TB External SSD', 'Storage', 'Portable USB-C solid-state drive', 55.00, 89.99, 0.08, 'Available', 11),
('Wi-Fi Router', 'Networking', 'Dual-band wireless router', 40.00, 69.99, 0.00, 'Available', 9),
('Office Chair', 'Home Office', 'Ergonomic adjustable office chair', 90.00, 149.99, 0.12, 'Available', 7),
('Water Bottle', 'Sports', 'Insulated 750ml bottle', 5.00, 15.99, 0.05, 'Available', 10),
('24-inch Monitor', 'Electronics', 'Full HD office monitor', 100.00, 159.99, 0.07, 'Available', 11),
('Portable Speaker', 'Electronics', 'Compact Bluetooth speaker', 20.00, 49.99, 0.10, 'Available', 1),
('Notebook Set', 'Stationery', 'Pack of premium notebooks', 3.00, 9.99, 0.00, 'Available', 7);

-- 15 inventory rows, one for each product.
-- Products 1-12 intentionally start exactly at their reorder thresholds.
-- When one unit is ordered, the trigger creates a low-stock alert.
INSERT INTO inventory_004
(product_id_004, stock_quantity_004, reorder_threshold_004)
VALUES
(1, 10, 10),
(2, 8, 8),
(3, 6, 6),
(4, 12, 12),
(5, 9, 9),
(6, 7, 7),
(7, 11, 11),
(8, 8, 8),
(9, 5, 5),
(10, 6, 6),
(11, 4, 4),
(12, 7, 7),
(13, 20, 5),
(14, 25, 5),
(15, 40, 10);

-- 12 customers
INSERT INTO customers_004
(customer_name_004, email_004, phone_004, address_004, is_member_004)
VALUES
('Alice Wong', 'alice@example.com', '555-1001', '1 Main St', TRUE),
('Brian Smith', 'brian@example.com', '555-1002', '2 Oak Ave', TRUE),
('Chloe Martin', 'chloe@example.com', '555-1003', '3 Pine Rd', TRUE),
('David Lee', 'david@example.com', '555-1004', '4 Elm St', TRUE),
('Emma Wilson', 'emma@example.com', '555-1005', '5 Lake Drive', TRUE),
('Omar Hassan', 'omar@example.com', '555-1006', '6 Central Road', TRUE),
('Lina Chen', 'lina@example.com', '555-1007', '7 Green Lane', TRUE),
('Noah Davis', 'noah@example.com', '555-1008', '8 West Street', TRUE),
('Sara Ahmed', 'sara@example.com', '555-1009', '9 King Avenue', TRUE),
('Michael Lee', 'michael@example.com', '555-1010', '10 River Road', TRUE),
('Olivia Brown', 'olivia@example.com', '555-1011', '11 Garden Street', TRUE),
('Yusuf Karim', 'yusuf@example.com', '555-1012', '12 University Road', TRUE);

-- 14 orders
INSERT INTO orders_004
(customer_id_004, status_004, total_amount_004)
VALUES
(1, 'Pending', 0),
(2, 'Pending', 0),
(3, 'Pending', 0),
(4, 'Pending', 0),
(5, 'Pending', 0),
(6, 'Pending', 0),
(7, 'Pending', 0),
(8, 'Pending', 0),
(9, 'Pending', 0),
(10, 'Pending', 0),
(11, 'Pending', 0),
(12, 'Pending', 0),
(1, 'Pending', 0),
(2, 'Pending', 0);

-- 20 order items.
-- The first 12 rows each reduce products 1-12 below their thresholds,
-- so the low-stock trigger creates 12 alert records automatically.
INSERT INTO order_items_004
(order_id_004, product_id_004, quantity_004, unit_price_004)
VALUES
(1, 1, 1, 19.99),
(1, 13, 1, 159.99),
(2, 2, 1, 79.99),
(3, 3, 1, 14.99),
(3, 14, 1, 49.99),
(4, 4, 1, 12.99),
(5, 5, 1, 22.99),
(5, 15, 2, 9.99),
(6, 6, 1, 24.99),
(7, 7, 1, 59.99),
(7, 13, 1, 159.99),
(8, 8, 1, 34.99),
(9, 9, 1, 89.99),
(9, 14, 1, 49.99),
(10, 10, 1, 69.99),
(11, 11, 1, 149.99),
(11, 15, 1, 9.99),
(12, 12, 1, 15.99),
(13, 13, 1, 159.99),
(14, 14, 1, 49.99);

-- Recalculate all order totals.
SET SQL_SAFE_UPDATES = 0;

UPDATE orders_004 AS o
SET total_amount_004 = (
    SELECT COALESCE(SUM(oi.subtotal_004), 0)
    FROM order_items_004 AS oi
    WHERE oi.order_id_004 = o.order_id_004
);

SET SQL_SAFE_UPDATES = 1;

-- Complete the first 12 orders.
-- This fires trg_calc_member_points_004 twelve times,
-- creating 12 points_records_004 rows.
UPDATE orders_004
SET status_004 = 'Completed'
WHERE order_id_004 BETWEEN 1 AND 12;

-- Keep two additional orders in different states for query testing.
UPDATE orders_004 SET status_004 = 'Pending' WHERE order_id_004 = 13;
UPDATE orders_004 SET status_004 = 'Processing' WHERE order_id_004 = 14;

-- 13 payments: 12 paid payments for completed orders and 1 pending payment.
INSERT INTO payments_004
(order_id_004, amount_004, payment_method_004, payment_status_004)
VALUES
(1, 179.98, 'CreditCard', 'Paid'),
(2, 79.99, 'MobilePay', 'Paid'),
(3, 64.98, 'DebitCard', 'Paid'),
(4, 12.99, 'Cash', 'Paid'),
(5, 42.97, 'CreditCard', 'Paid'),
(6, 24.99, 'Cash', 'Paid'),
(7, 219.98, 'MobilePay', 'Paid'),
(8, 34.99, 'DebitCard', 'Paid'),
(9, 139.98, 'CreditCard', 'Paid'),
(10, 69.99, 'MobilePay', 'Paid'),
(11, 159.98, 'CreditCard', 'Paid'),
(12, 15.99, 'Cash', 'Paid'),
(13, 159.99, 'CreditCard', 'Pending');


-- =====================================================================
-- 6. CRUD OPERATION EXAMPLES
-- =====================================================================

-- CREATE: add a new product
INSERT INTO products_004 (product_name_004, category_004, description_004, purchase_price_004, sale_price_004, member_discount_004, status_004, supplier_id_004)
VALUES ('Smart Watch', 'Electronics', 'Fitness tracking smart watch', 45.00, 89.99, 0.10, 'Available', 11);

-- CREATE: add a new customer
INSERT INTO customers_004 (customer_name_004, email_004, phone_004, address_004, is_member_004)
VALUES ('Kevin Moore', 'kevin.moore@example.com', '555-1099', '99 Maple Street', TRUE);

-- READ: get product info
SELECT * FROM products_004 WHERE status_004 = 'Available';

-- READ: get a customer's order history
SELECT * FROM orders_004 WHERE customer_id_004 = 1;

-- READ: current inventory levels
SELECT p.product_name_004, i.stock_quantity_004, i.reorder_threshold_004
FROM inventory_004 i JOIN products_004 p ON i.product_id_004 = p.product_id_004;

-- UPDATE: change a product's price
UPDATE products_004 SET sale_price_004 = 17.99 WHERE product_id_004 = 1;

-- UPDATE: mark an order as Completed
UPDATE orders_004 SET status_004 = 'Completed' WHERE order_id_004 = 3;

-- DELETE: remove an obsolete/unavailable product
-- (only works if no order_items/inventory rows reference it, or use with care)
-- DELETE FROM products_004 WHERE product_id_004 = 6;

-- DELETE: remove a customer record (cascades to their orders)
-- DELETE FROM customers_004 WHERE customer_id_004 = 3;


-- =====================================================================
-- 7. SINGLE-TABLE QUERIES  (10 required)
-- =====================================================================

-- 7.1 List all available products
SELECT product_name_004, sale_price_004 FROM products_004 WHERE status_004 = 'Available';

-- 7.2 List products sorted by price descending
SELECT product_name_004, sale_price_004 FROM products_004 ORDER BY sale_price_004 DESC;

-- 7.3 Count how many products exist per category_004
SELECT category_004, COUNT(*) AS num_products_004 FROM products_004 GROUP BY category_004;

-- 7.4 Find all members
SELECT customer_name_004, email_004 FROM customers_004 WHERE is_member_004 = TRUE;

-- 7.5 Find customers with more than 0 points
SELECT customer_name_004, total_points_004 FROM customers_004 WHERE total_points_004 > 0;

-- 7.6 List all completed orders
SELECT order_id_004, order_date_004, total_amount_004 FROM orders_004 WHERE status_004 = 'Completed';

-- 7.7 Average order value
SELECT AVG(total_amount_004) AS avg_order_value_004 FROM orders_004;

-- 7.8 List all pending payments
SELECT * FROM payments_004 WHERE payment_status_004 = 'Pending';

-- 7.9 Products with stock below 10
SELECT product_id_004, stock_quantity_004 FROM inventory_004 WHERE stock_quantity_004 < 10;

-- 7.10 Most recent low stock alerts
SELECT * FROM low_stock_alerts_004 ORDER BY alert_date_004 DESC;


-- =====================================================================
-- 8. COMPLEX MULTI-TABLE QUERIES  (5 required: JOIN / GROUP BY / subquery)
-- =====================================================================

-- 8.1 JOIN: full order details with customer name and product names
SELECT o.order_id_004, c.customer_name_004, p.product_name_004, oi.quantity_004, oi.subtotal_004
FROM orders_004 o
JOIN customers_004 c   ON o.customer_id_004 = c.customer_id_004
JOIN order_items_004 oi ON o.order_id_004 = oi.order_id_004
JOIN products_004 p     ON oi.product_id_004 = p.product_id_004;

-- 8.2 GROUP BY: total spent per customer, only for completed orders
SELECT c.customer_name_004, SUM(o.total_amount_004) AS total_spent_004
FROM customers_004 c
JOIN orders_004 o ON c.customer_id_004 = o.customer_id_004
WHERE o.status_004 = 'Completed'
GROUP BY c.customer_name_004
ORDER BY total_spent_004 DESC;

-- 8.3 Subquery: products that have never been ordered
SELECT product_name_004 FROM products_004
WHERE product_id_004 NOT IN (SELECT DISTINCT product_id_004 FROM order_items_004);

-- 8.4 JOIN + GROUP BY: supplier performance (revenue generated per supplier)
SELECT s.supplier_name_004, SUM(oi.subtotal_004) AS revenue_generated_004
FROM suppliers_004 s
JOIN products_004 p     ON s.supplier_id_004 = p.supplier_id_004
JOIN order_items_004 oi ON p.product_id_004 = oi.product_id_004
JOIN orders_004 o        ON oi.order_id_004 = o.order_id_004
WHERE o.status_004 = 'Completed'
GROUP BY s.supplier_name_004;

-- 8.5 Subquery + JOIN: customers whose total spend is above the average customer spend
SELECT c.customer_name_004, SUM(o.total_amount_004) AS total_spent_004
FROM customers_004 c
JOIN orders_004 o ON c.customer_id_004 = o.customer_id_004
WHERE o.status_004 = 'Completed'
GROUP BY c.customer_id_004, c.customer_name_004
HAVING SUM(o.total_amount_004) > (
    SELECT AVG(customer_total_004)
    FROM (
        SELECT SUM(o2.total_amount_004) AS customer_total_004
        FROM orders_004 o2
        WHERE o2.status_004 = 'Completed'
        GROUP BY o2.customer_id_004
    ) AS customer_spending_004
);


-- =====================================================================
-- 9. QUICK CHECKS ON THE VIEWS / TRIGGERS YOU JUST BUILT
-- =====================================================================
SELECT * FROM vw_cashier_product_info_004;
SELECT * FROM vw_product_sales_stats_004;
SELECT * FROM vw_member_discount_products_004;
SELECT * FROM points_records_004;
SELECT * FROM low_stock_alerts_004;
SELECT * FROM products_004;

-- =====================================================================
-- 10. FINAL VERIFICATION
-- =====================================================================
SELECT DATABASE() AS active_database_004;

SELECT 'BASE TABLES' AS object_type_004, COUNT(*) AS object_count_004
FROM information_schema.tables
WHERE table_schema = DATABASE()
  AND table_type = 'BASE TABLE'
UNION ALL
SELECT 'VIEWS', COUNT(*)
FROM information_schema.views
WHERE table_schema = DATABASE();

SHOW TRIGGERS FROM online_store_004;

SELECT
    table_name AS table_name_004,
    index_name AS index_name_004,
    column_name AS column_name_004,
    non_unique AS non_unique_004
FROM information_schema.statistics
WHERE table_schema = DATABASE()
ORDER BY table_name, index_name, seq_in_index;


-- Verify that every project column name ends with _004.
-- Expected result: 0 rows.
SELECT
    table_name AS table_name_004,
    column_name AS column_name_004
FROM information_schema.columns
WHERE table_schema = DATABASE()
  AND table_name LIKE '%_004'
  AND column_name NOT LIKE '%\_004' ESCAPE '\\';


-- =====================================================================
-- 11. VERIFY MORE THAN 10 ROWS IN EVERY BASE TABLE
-- =====================================================================
SELECT 'suppliers_004' AS table_name_004, COUNT(*) AS row_count_004 FROM suppliers_004
UNION ALL SELECT 'products_004', COUNT(*) FROM products_004
UNION ALL SELECT 'customers_004', COUNT(*) FROM customers_004
UNION ALL SELECT 'orders_004', COUNT(*) FROM orders_004
UNION ALL SELECT 'order_items_004', COUNT(*) FROM order_items_004
UNION ALL SELECT 'payments_004', COUNT(*) FROM payments_004
UNION ALL SELECT 'inventory_004', COUNT(*) FROM inventory_004
UNION ALL SELECT 'points_records_004', COUNT(*) FROM points_records_004
UNION ALL SELECT 'low_stock_alerts_004', COUNT(*) FROM low_stock_alerts_004
ORDER BY table_name_004;

-- =====================================================================
-- END OF SCRIPT
-- =====================================================================
