-- =====================================================================
-- DBMS MINI PROJECT: SAMPLE SEED DATA
-- Authors: Aditi B (1BI23EC007), Nandan Sharma (1BI23EC093)
-- Database: online_shop
-- =====================================================================

USE online_shop;

-- Disable foreign key checks for clean re-seeding
SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE review;
TRUNCATE TABLE payment;
TRUNCATE TABLE order_item;
TRUNCATE TABLE orders;
TRUNCATE TABLE product;
TRUNCATE TABLE category;
TRUNCATE TABLE customer;
TRUNCATE TABLE stock_audit;

SET FOREIGN_KEY_CHECKS = 1;

-- ---------------------------------------------------------------------
-- 1. INSERT CATEGORIES
-- ---------------------------------------------------------------------
INSERT INTO category (cat_id, cat_name, description) VALUES
(1, 'Electronics', 'Gadgets, accessories and computing hardware'),
(2, 'Clothing', 'Men and women casual and formal apparel'),
(3, 'Stationery', 'Notebooks, writing instruments and office supplies'),
(4, 'Books', 'Academic textbooks, reference manuals and fiction'),
(5, 'Home', 'Kitchen essentials, drinkware and daily utility items');

-- ---------------------------------------------------------------------
-- 2. INSERT CUSTOMERS (password for all sample users is 'password123', admin is 'admin123')
-- ---------------------------------------------------------------------
-- SHA256 of 'password123' = ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f
-- SHA256 of 'admin123'    = 240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9
INSERT INTO customer (cust_id, name, email, phone, password_hash, address, city) VALUES
(1, 'Aditi B', 'aditi@example.com', '9876543210', 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f', '12, MG Road', 'Bengaluru'),
(2, 'Nandan Sharma', 'nandan@example.com', '9876543211', 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f', '45, Indiranagar', 'Bengaluru'),
(3, 'System Administrator', 'admin@shop.com', '9900112233', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'BIT Campus, VV Puram', 'Bengaluru');

-- ---------------------------------------------------------------------
-- 3. INSERT PRODUCTS (Matches Table 2.4, Fig 3.3, Fig 3.6)
-- ---------------------------------------------------------------------
INSERT INTO product (prod_id, prod_name, price, stock_qty, reorder_level, cat_id) VALUES
(101, 'Wireless Mouse', 599.00, 25, 10, 1),
(102, 'Cotton T-Shirt', 449.00, 40, 10, 2),
(103, 'Notebook (A4)', 60.00, 120, 20, 3),
(104, 'Python Cookbook', 850.00, 8, 10, 4),   -- Low stock (8 < 10)
(105, 'Steel Water Bottle', 325.00, 0, 15, 5), -- Out of stock (0 < 15)
(106, 'Mechanical Keyboard', 2499.00, 15, 5, 1),
(107, 'Denim Jacket', 1299.00, 18, 5, 2),
(108, 'Gel Pens Pack', 150.00, 50, 10, 3),
(109, 'Database System Concepts', 950.00, 12, 5, 4),
(110, 'Ceramic Coffee Mug', 220.00, 35, 10, 5);

-- ---------------------------------------------------------------------
-- 4. INSERT SAMPLE ORDERS & ITEMS (Matches Fig 3.4, Fig 3.5)
-- ---------------------------------------------------------------------
-- Order 1001 (Placed, customer Aditi)
INSERT INTO orders (order_id, cust_id, order_date, status, total_amount, ship_address) VALUES
(1001, 1, '2026-11-12 10:20:00', 'Placed', 1749.00, '12, MG Road, Bengaluru');

INSERT INTO order_item (order_id, prod_id, quantity, unit_price) VALUES
(1001, 101, 1, 599.00),
(1001, 103, 5, 60.00),
(1001, 104, 1, 850.00);

INSERT INTO payment (pay_id, order_id, pay_date, amount, method, pay_status) VALUES
(1, 1001, '2026-11-12 10:21:00', 1749.00, 'UPI', 'Paid');

-- Order 1002 (Shipped, customer Nandan)
INSERT INTO orders (order_id, cust_id, order_date, status, total_amount, ship_address) VALUES
(1002, 2, '2026-11-10 14:15:00', 'Shipped', 449.00, '45, Indiranagar, Bengaluru');

INSERT INTO order_item (order_id, prod_id, quantity, unit_price) VALUES
(1002, 102, 1, 449.00);

INSERT INTO payment (pay_id, order_id, pay_date, amount, method, pay_status) VALUES
(2, 1002, '2026-11-10 14:16:00', 449.00, 'COD', 'Pending');

-- Order 1003 (Delivered, customer Aditi)
INSERT INTO orders (order_id, cust_id, order_date, status, total_amount, ship_address) VALUES
(1003, 1, '2026-11-05 16:45:00', 'Delivered', 850.00, '12, MG Road, Bengaluru');

INSERT INTO order_item (order_id, prod_id, quantity, unit_price) VALUES
(1003, 104, 1, 850.00);

INSERT INTO payment (pay_id, order_id, pay_date, amount, method, pay_status) VALUES
(3, 1003, '2026-11-05 16:46:00', 850.00, 'Card', 'Paid');

-- Order 1004 (Cancelled, customer Nandan)
INSERT INTO orders (order_id, cust_id, order_date, status, total_amount, ship_address) VALUES
(1004, 2, '2026-11-01 11:00:00', 'Cancelled', 60.00, '45, Indiranagar, Bengaluru');

INSERT INTO order_item (order_id, prod_id, quantity, unit_price) VALUES
(1004, 103, 1, 60.00);

INSERT INTO payment (pay_id, order_id, pay_date, amount, method, pay_status) VALUES
(4, 1004, '2026-11-01 11:01:00', 60.00, 'NetBanking', 'Pending');

-- ---------------------------------------------------------------------
-- 5. INSERT CUSTOMER REVIEWS (Matches Fig 3.3 Ratings)
-- ---------------------------------------------------------------------
INSERT INTO review (review_id, cust_id, prod_id, rating, comment, review_date) VALUES
(1, 1, 101, 4, 'Very smooth wireless connection and responsive tracking.', '2026-11-06 18:00:00'),
(2, 2, 101, 5, 'Battery lasts for months, comfortable ergonomic grip.', '2026-11-07 11:30:00'),
(3, 2, 102, 4, '100% pure cotton, soft and well stitched.', '2026-11-11 15:20:00'),
(4, 1, 103, 5, 'Superior 80gsm paper, ink never smudges.', '2026-11-09 09:10:00'),
(5, 1, 104, 5, 'Essential handbook for advanced Python programming!', '2026-11-08 12:00:00'),
(6, 2, 105, 4, 'Keeps cold beverages chilled for 18+ hours.', '2026-11-04 14:00:00');

-- ---------------------------------------------------------------------
-- 6. INSERT STOCK AUDIT HISTORY (Matches Fig 3.7)
-- ---------------------------------------------------------------------
TRUNCATE TABLE stock_audit;

INSERT INTO stock_audit (prod_id, old_qty, new_qty, changed_on, reason) VALUES
(102, 40, 38, '2026-11-12 10:21:00', 'Stock changed'),
(103, 120, 115, '2026-11-12 10:21:00', 'Stock changed'),
(104, 8, 9, '2026-11-13 09:05:00', 'Stock changed'),
(101, 25, 26, '2026-11-14 16:40:00', 'Stock changed');
