# Online Shopping Management System (DBMS Mini Project)

**Visvesvaraya Technological University (VTU), Belagavi**  
**Bangalore Institute of Technology (BIT), Bengaluru - 560004**  
**Department of Computer Science and Engineering**  
**Academic Year:** 2026 – 2027  

**Submitted by:**  
- **Aditi B** — USN: `1BI23EC007` (Branch: ECE)  
- **Nandan Sharma** — USN: `1BI23EC093` (Branch: ECE)  

---

## 1. Project Overview

The **Online Shopping Management System** is a database-driven desktop software application engineered with a **Python (Tkinter/ttk)** front-end and a normalized **MySQL 8.0 (InnoDB)** back-end. 

The primary emphasis is on **database integrity, transaction management, normalization (up to 3NF/BCNF), and automated stock control through active database triggers**, ensuring that critical business rules are strictly enforced at the database engine level without depending solely on client application code.

### Key Highlights
- **Normalized Relational Schema**: 8 tables in 3NF / BCNF with referential integrity (`ON DELETE RESTRICT` / `ON DELETE CASCADE`), CHECK constraints, and domain constraints.
- **Active Database Triggers**: 4 active triggers automating stock validation, inventory decrements, automatic stock restoration upon cancellation, and audit logging.
- **ACID Transaction Control**: Multi-table atomic checkout using `START TRANSACTION`, `COMMIT`, and `ROLLBACK` on errors.
- **Desktop Graphical Interface**: Custom Tkinter/ttk user interface supporting Customer and Administrator workflows, real-time search, category filtering, cart management, and graphical business reports.
- **SQL Injection Prevention**: 100% parameterised SQL execution (`%s` placeholders) via `mysql-connector-python`.

---

## 2. System Architecture

```
+-------------------------------------------------------------+
|                      CLIENT LAYER                           |
|       Python 3 Desktop GUI (Tkinter / ttk Widgets)          |
|  - Login & Registration (Split Panel)                       |
|  - Customer Catalogue, Cart, Order History & Reviews        |
|  - Administrator Products, Categories, Orders & Reports     |
+-------------------------------------------------------------+
                              |
                              v
+-------------------------------------------------------------+
|                     CONNECTOR LAYER                         |
|                 mysql-connector-python                      |
|  - Parameterised Queries (%s)                               |
|  - Transaction Management (Commit / Rollback)               |
|  - Trigger Exception Handling (SQLSTATE 45000)              |
+-------------------------------------------------------------+
                              |
                              v
+-------------------------------------------------------------+
|                     DATABASE LAYER                          |
|                   MySQL 8.0 (InnoDB)                        |
|  8 Normalized Tables:                                       |
|    category, customer, product, orders, order_item,         |
|    payment, review, stock_audit                             |
|  4 Active Triggers:                                         |
|    trg_check_stock, trg_reduce_stock,                       |
|    trg_restore_stock, trg_stock_audit                       |
+-------------------------------------------------------------+
```

---

## 3. Database Design & Relational Schema

### 3.1 Entities and Attributes
1. **`customer`**: `cust_id` (PK), `name`, `email` (UNIQUE), `phone`, `password_hash` (SHA-256), `address`, `city`
2. **`category`**: `cat_id` (PK), `cat_name` (UNIQUE), `description`
3. **`product`**: `prod_id` (PK), `prod_name`, `price`, `stock_qty`, `reorder_level`, `cat_id` (FK -> `category.cat_id`)
4. **`orders`**: `order_id` (PK), `cust_id` (FK -> `customer.cust_id`), `order_date`, `status` (`'Placed' | 'Shipped' | 'Delivered' | 'Cancelled'`), `total_amount`, `ship_address`
5. **`order_item`**: `order_id` (FK -> `orders.order_id`), `prod_id` (FK -> `product.prod_id`), `quantity`, `unit_price` *(Composite PK: `order_id`, `prod_id`)*
6. **`payment`**: `pay_id` (PK), `order_id` (FK -> `orders.order_id`, UNIQUE), `pay_date`, `amount`, `method` (`'COD' | 'UPI' | 'Card' | 'NetBanking'`), `pay_status` (`'Paid' | 'Pending'`)
7. **`review`**: `review_id` (PK), `cust_id` (FK -> `customer.cust_id`), `prod_id` (FK -> `product.prod_id`), `rating` (CHECK 1-5), `comment`, `review_date`
8. **`stock_audit`**: `log_id` (PK), `prod_id`, `old_qty`, `new_qty`, `changed_on`, `reason` *(Maintained automatically by triggers)*

### 3.2 Database Triggers

| Trigger Name | Event | Target Table | Functionality |
| :--- | :--- | :--- | :--- |
| **`trg_check_stock`** | `BEFORE INSERT` | `order_item` | Checks available product stock. If `NEW.quantity > product.stock_qty`, raises custom exception: `SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient stock for this product';` aborting the order item insert. |
| **`trg_reduce_stock`** | `AFTER INSERT` | `order_item` | Decrements `product.stock_qty` by `NEW.quantity` automatically. |
| **`trg_restore_stock`** | `AFTER UPDATE` | `orders` | When an order's status transitions to `'Cancelled'`, it executes an inner join across `order_item` and restores every item's quantity back to `product.stock_qty`. |
| **`trg_stock_audit`** | `AFTER UPDATE` | `product` | Whenever `product.stock_qty` changes (via sale, restocking, or cancellation), logs `prod_id`, `old_qty`, `new_qty`, and timestamp into `stock_audit`. |

---

## 4. Project Directory Structure

```
DBMS_project/
├── schema.sql              # MySQL DDL definitions, tables, constraints & triggers
├── seed_data.sql           # Realistic demonstration dataset matching project report
├── config.py               # Configuration loader & persistent JSON helper
├── db_config.json          # Database connection parameters (Host, User, Port, Password)
├── db.py                   # Connector logic, script runner & test utilities
├── auth.py                 # Registration, login authentication & SHA-256 password hashing
├── catalogue.py            # Catalogue queries, category filters, sorting, and reviews
├── orders.py               # Transactional checkout, payment records & order cancellation
├── admin.py                # Admin CRUD operations, inventory management & report queries
├── setup_database.py       # One-click command-line database initialization utility
├── main.py                 # Complete Tkinter graphical user interface application
├── requirements.txt        # Python dependency manifest
└── README.md               # Complete project documentation & viva guide
```

---

## 5. Prerequisites & Installation

### Step 1: Ensure Python and MySQL are Installed
- Python 3.10+ (Includes `tkinter`)
- MySQL Server 8.0+

### Step 2: Install Python Connector
Open terminal in the project directory:
```bash
pip install -r requirements.txt
```

### Step 3: Initialize the MySQL Database
You can set up the database in **either of two ways**:

#### Method A: Using the Automated Setup Script (Recommended)
Run:
```bash
python setup_database.py --user root --password your_mysql_password
```
*(If your root user has no password, simply run `python setup_database.py`)*

#### Method B: Through MySQL Workbench / Command Line Client
Execute `schema.sql` followed by `seed_data.sql`:
```bash
mysql -u root -p < schema.sql
mysql -u root -p < seed_data.sql
```

#### Method C: Through the GUI Application directly
Simply launch `python main.py`. If the connection is not yet configured, click **"Database Settings"** on the bottom right, enter your MySQL root password, and click **"Initialize / Reset DB"**!

---

## 6. Running the Application

Start the desktop application:
```bash
python main.py
```

### Default Demo Credentials

| Role | Email | Password | Description |
| :--- | :--- | :--- | :--- |
| **Customer 1** | `aditi@example.com` | `password123` | Has existing placed, shipped, and delivered orders |
| **Customer 2** | `nandan@example.com` | `password123` | Has existing shipped and cancelled orders |
| **Administrator** | `admin@shop.com` | `admin123` | Direct access to Admin Inventory & Reports Portal |

*(Tip: The login screen has quick one-click **"Customer (Aditi)"** and **"Admin"** autofill buttons for fast viva demonstrations!)*

---

## 7. Viva Voce Demo Guide (How to Demonstrate to Examiners)

### Demonstration 1: Preventing Overselling via `trg_check_stock`
1. Log in as Customer (`aditi@example.com` / `password123`).
2. Notice the product **"Python Cookbook"** has only **8** in stock.
3. Select "Python Cookbook", set quantity to **10**, and click **"Add to Cart"**.
4. Open **"My Cart"** and click **"Place Order and Pay"**.
5. **Expected Result**: The transaction is immediately aborted and rolled back. A dialog pops up displaying:
   `Order failed: Insufficient stock for this product`
   *Explanation for examiner*: The trigger `trg_check_stock` intercepted the `BEFORE INSERT` event on `order_item` and executed `SIGNAL SQLSTATE '45000'`.

### Demonstration 2: Automatic Stock Reduction & Audit Logging
1. Select **"Wireless Mouse"** (Stock: 25).
2. Set Quantity = 2 and click **"Add to Cart"**.
3. In Cart, click **"Place Order and Pay"**.
4. **Expected Result**: Order is placed successfully!
5. Check the catalogue: "Wireless Mouse" stock is now **23** (reduced automatically by `trg_reduce_stock`).
6. Log in as **Admin** (`admin@shop.com` / `admin123`), navigate to **Reports -> Stock Audit**:
   A new entry is recorded showing `old_qty: 25`, `new_qty: 23`, `Reason: Stock changed`.

### Demonstration 3: Order Cancellation & Inventory Restoration via `trg_restore_stock`
1. In Customer portal, click **"My Orders"**.
2. Select any order in **'Placed'** status and click **"Cancel Selected Order"**.
3. **Expected Result**: Order status changes to `'Cancelled'`. The trigger `trg_restore_stock` fires on `orders` and automatically adds the ordered quantities back to `product.stock_qty`.

### Demonstration 4: Verified Review Restriction
1. Click **"Write Review"** on a product that you haven't received yet (e.g. a product not in a 'Delivered' order).
2. **Expected Result**: The system checks `orders.status = 'Delivered'` and prevents the review:  
   `"You can only write a review for products that have been delivered to you."`
3. If reviewing a product from an order marked 'Delivered' (e.g. Python Cookbook from Order #1003), the review is saved and average rating in the catalogue updates automatically!

### Demonstration 5: Admin Reports (Section 5.5)
1. Switch to the Admin portal.
2. Click **Reports**:
   - **Low Stock**: Identifies products with `stock_qty < reorder_level` for restocking.
   - **Sales by Category**: Aggregate revenue grouped by category (excluding cancelled orders).
   - **Top Selling**: Highest selling products ranked by units sold.
   - **Stock Audit**: Complete database trigger audit trail.

---

## 8. Common DBMS Viva Voce Questions & Answers

#### Q1: What is Normalization and up to what normal form is your schema normalized?
> **Answer**: Normalization is the formal process of decomposing relations to minimize data redundancy and eliminate insert, update, and delete anomalies. Our database is normalized up to **3NF** (Third Normal Form) and satisfies **BCNF** (Boyce-Codd Normal Form) because every determinant in every functional dependency is a candidate key.

#### Q2: Why store `total_amount` in `orders` and `unit_price` in `order_item` if they can be calculated?
> **Answer**: This is a deliberate design practice known as **controlled redundancy**. Product prices fluctuate over time. If a product's price increases next month, past historical invoices must retain the exact price and total at the moment the sale took place. `total_amount` is updated inside the same ACID transaction as the order items, ensuring 100% consistency.

#### Q3: What is the difference between `ON DELETE CASCADE` and `ON DELETE RESTRICT` in your design?
> **Answer**: 
> - We used `ON DELETE CASCADE` on `order_item` with respect to `orders`: if an order record is deleted, its individual line items are also removed.
> - We used `ON DELETE RESTRICT` on `orders` with respect to `customer`: a customer cannot be deleted while they have order records attached. Similarly, a `category` cannot be deleted if products still belong to it, protecting referential integrity.

#### Q4: Why use Database Triggers instead of writing the stock checks in Python code?
> **Answer**: 
> 1. **Data Integrity Guarantee**: If an administrator or external application inserts orders via MySQL Workbench, an API, or a mobile app, the database triggers still fire and enforce stock rules.
> 2. **Concurrency & Atomicity**: Triggers run inside the database transaction engine, preventing race conditions (e.g., two users purchasing the last item at the exact same millisecond).

#### Q5: What does `SIGNAL SQLSTATE '45000'` mean in MySQL?
> **Answer**: `SQLSTATE '45000'` is the standard ANSI SQL error code representing an "unhandled user-defined exception". In MySQL stored procedures and triggers, `SIGNAL SQLSTATE '45000'` allows developers to halt the query execution and return a custom error message to the client application.

#### Q6: How does the system prevent SQL Injection?
> **Answer**: Every query across all modules uses **parameterised SQL execution** (passing parameters as tuples using `%s` placeholders to `cursor.execute(sql, params)`). The database driver safely escapes and treats all user inputs strictly as literal values, never executable SQL commands.

---

## 9. Conclusion
This DBMS Mini Project provides an end-to-end realization of database management concepts: from E-R modeling and relational mapping to triggers, transaction boundaries, and a user-friendly graphical desktop client.
