-- =====================================================================
-- DBMS MINI PROJECT: ONLINE SHOPPING MANAGEMENT SYSTEM
-- Authors: Aditi B (1BI23EC007), Nandan Sharma (1BI23EC093)
-- Institution: Bangalore Institute of Technology (BIT), Bengaluru
-- Affiliated to: Visvesvaraya Technological University (VTU), Belagavi
-- Back-End: MySQL 8.0 (InnoDB)
-- =====================================================================

CREATE DATABASE IF NOT EXISTS online_shop;
USE online_shop;

-- Drop triggers if they already exist
DROP TRIGGER IF EXISTS trg_check_stock;
DROP TRIGGER IF EXISTS trg_reduce_stock;
DROP TRIGGER IF EXISTS trg_restore_stock;
DROP TRIGGER IF EXISTS trg_stock_audit;

-- Drop tables in reverse foreign-key dependency order
DROP TABLE IF EXISTS review;
DROP TABLE IF EXISTS payment;
DROP TABLE IF EXISTS order_item;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS product;
DROP TABLE IF EXISTS category;
DROP TABLE IF EXISTS customer;
DROP TABLE IF EXISTS stock_audit;

-- ---------------------------------------------------------------------
-- TABLE 1: CATEGORY
-- ---------------------------------------------------------------------
CREATE TABLE category (
    cat_id INT AUTO_INCREMENT PRIMARY KEY,
    cat_name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(200)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- TABLE 2: CUSTOMER
-- ---------------------------------------------------------------------
CREATE TABLE customer (
    cust_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(60) NOT NULL,
    email VARCHAR(80) NOT NULL UNIQUE,
    phone VARCHAR(15),
    password_hash CHAR(64) NOT NULL,
    address VARCHAR(150),
    city VARCHAR(40)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- TABLE 3: PRODUCT
-- ---------------------------------------------------------------------
CREATE TABLE product (
    prod_id INT AUTO_INCREMENT PRIMARY KEY,
    prod_name VARCHAR(80) NOT NULL,
    price DECIMAL(10,2) NOT NULL CHECK (price > 0),
    stock_qty INT NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    reorder_level INT NOT NULL DEFAULT 10,
    cat_id INT NOT NULL,
    FOREIGN KEY (cat_id) REFERENCES category(cat_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- TABLE 4: ORDERS
-- ---------------------------------------------------------------------
CREATE TABLE orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    cust_id INT NOT NULL,
    order_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(12) NOT NULL DEFAULT 'Placed' 
        CHECK (status IN ('Placed', 'Shipped', 'Delivered', 'Cancelled')),
    total_amount DECIMAL(12,2) DEFAULT 0,
    ship_address VARCHAR(150),
    FOREIGN KEY (cust_id) REFERENCES customer(cust_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- TABLE 5: ORDER_ITEM
-- ---------------------------------------------------------------------
CREATE TABLE order_item (
    order_id INT NOT NULL,
    prod_id INT NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (order_id, prod_id),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
        ON DELETE CASCADE,
    FOREIGN KEY (prod_id) REFERENCES product(prod_id)
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- TABLE 6: PAYMENT
-- ---------------------------------------------------------------------
CREATE TABLE payment (
    pay_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL UNIQUE,
    pay_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    amount DECIMAL(12,2) NOT NULL,
    method VARCHAR(12) NOT NULL 
        CHECK (method IN ('COD', 'UPI', 'Card', 'NetBanking')),
    pay_status VARCHAR(10) NOT NULL 
        CHECK (pay_status IN ('Paid', 'Pending')),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- TABLE 7: REVIEW
-- ---------------------------------------------------------------------
CREATE TABLE review (
    review_id INT AUTO_INCREMENT PRIMARY KEY,
    cust_id INT NOT NULL,
    prod_id INT NOT NULL,
    rating INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment VARCHAR(255),
    review_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cust_id) REFERENCES customer(cust_id),
    FOREIGN KEY (prod_id) REFERENCES product(prod_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- TABLE 8: STOCK_AUDIT (Maintained solely by triggers)
-- ---------------------------------------------------------------------
CREATE TABLE stock_audit (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    prod_id INT NOT NULL,
    old_qty INT,
    new_qty INT,
    changed_on DATETIME DEFAULT CURRENT_TIMESTAMP,
    reason VARCHAR(60)
) ENGINE=InnoDB;

-- =====================================================================
-- DATABASE TRIGGERS
-- =====================================================================

-- TRIGGER 1: Check available stock before an order item is inserted
DELIMITER $$
CREATE TRIGGER trg_check_stock
BEFORE INSERT ON order_item FOR EACH ROW
BEGIN
    DECLARE avail INT;
    SELECT stock_qty INTO avail FROM product
    WHERE prod_id = NEW.prod_id;
    IF NEW.quantity > avail THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Insufficient stock for this product';
    END IF;
END$$
DELIMITER ;

-- TRIGGER 2: Reduce stock automatically when order item is accepted
DELIMITER $$
CREATE TRIGGER trg_reduce_stock
AFTER INSERT ON order_item FOR EACH ROW
BEGIN
    UPDATE product 
    SET stock_qty = stock_qty - NEW.quantity
    WHERE prod_id = NEW.prod_id;
END$$
DELIMITER ;

-- TRIGGER 3: Restore stock if an order is cancelled
DELIMITER $$
CREATE TRIGGER trg_restore_stock
AFTER UPDATE ON orders FOR EACH ROW
BEGIN
    IF NEW.status = 'Cancelled' AND OLD.status <> 'Cancelled' THEN
        UPDATE product p 
        JOIN order_item oi ON p.prod_id = oi.prod_id
        SET p.stock_qty = p.stock_qty + oi.quantity
        WHERE oi.order_id = NEW.order_id;
    END IF;
END$$
DELIMITER ;

-- TRIGGER 4: Audit log every stock quantity change
DELIMITER $$
CREATE TRIGGER trg_stock_audit
AFTER UPDATE ON product FOR EACH ROW
BEGIN
    IF OLD.stock_qty <> NEW.stock_qty THEN
        INSERT INTO stock_audit(prod_id, old_qty, new_qty, reason)
        VALUES (OLD.prod_id, OLD.stock_qty, NEW.stock_qty, 'Stock changed');
    END IF;
END$$
DELIMITER ;
