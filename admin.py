from decimal import Decimal
from mysql.connector import Error
from db import get_connection

# ---------------------------------------------------------------------
# PRODUCT MANAGEMENT
# ---------------------------------------------------------------------
def get_all_products_admin():
    """Fetches all products for the admin panel with category name."""
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT p.prod_id, p.prod_name, c.cat_id, c.cat_name, 
                   p.price, p.stock_qty, p.reorder_level
            FROM product p
            JOIN category c ON p.cat_id = c.cat_id
            ORDER BY p.prod_id ASC
            """
        )
        products = cur.fetchall()
        cur.close()
        con.close()
        return products
    except Error as e:
        print(f"Error loading admin products: {e}")
        return []

def add_product(name, cat_id, price, stock, reorder_level):
    """Inserts a new product into the catalogue."""
    try:
        price_val = Decimal(str(price))
        stock_val = int(stock)
        reorder_val = int(reorder_level)

        if price_val <= 0:
            return False, "Price must be greater than zero."
        if stock_val < 0 or reorder_val < 0:
            return False, "Stock and reorder level cannot be negative."

        con = get_connection()
        cur = con.cursor()
        cur.execute(
            """
            INSERT INTO product (prod_name, cat_id, price, stock_qty, reorder_level)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (name.strip(), int(cat_id), price_val, stock_val, reorder_val)
        )
        con.commit()
        prod_id = cur.lastrowid
        cur.close()
        con.close()
        return True, f"Product '{name}' added successfully with ID #{prod_id}."
    except Error as e:
        return False, f"Database error: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"

def update_product(prod_id, name, cat_id, price, stock, reorder_level):
    """Updates an existing product's metadata and inventory."""
    try:
        price_val = Decimal(str(price))
        stock_val = int(stock)
        reorder_val = int(reorder_level)

        if price_val <= 0:
            return False, "Price must be greater than zero."
        if stock_val < 0 or reorder_val < 0:
            return False, "Stock and reorder level cannot be negative."

        con = get_connection()
        cur = con.cursor()
        # Updating stock_qty fires trg_stock_audit if stock changes!
        cur.execute(
            """
            UPDATE product
            SET prod_name = %s, cat_id = %s, price = %s, stock_qty = %s, reorder_level = %s
            WHERE prod_id = %s
            """,
            (name.strip(), int(cat_id), price_val, stock_val, reorder_val, int(prod_id))
        )
        con.commit()
        cur.close()
        con.close()
        return True, f"Product #{prod_id} updated successfully."
    except Error as e:
        return False, f"Database error: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"

def update_product_stock(prod_id, new_stock):
    """Directly updates stock quantity, firing trg_stock_audit."""
    try:
        stock_val = int(new_stock)
        if stock_val < 0:
            return False, "Stock quantity cannot be negative."

        con = get_connection()
        cur = con.cursor()
        cur.execute(
            "UPDATE product SET stock_qty = %s WHERE prod_id = %s",
            (stock_val, int(prod_id))
        )
        con.commit()
        cur.close()
        con.close()
        return True, f"Stock updated to {stock_val} for Product #{prod_id}."
    except Error as e:
        return False, f"Database error: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"

def delete_product(prod_id):
    """Deletes a product, protected by ON DELETE RESTRICT on order_item and review."""
    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute("DELETE FROM product WHERE prod_id = %s", (int(prod_id),))
        con.commit()
        cur.close()
        con.close()
        return True, f"Product #{prod_id} deleted successfully."
    except Error as e:
        if e.errno == 1451:  # Foreign key constraint fails
            return False, "Cannot delete this product because existing orders or reviews reference it. (Protected by Foreign Key RESTRICT)"
        return False, f"Database error: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"

# ---------------------------------------------------------------------
# CATEGORY MANAGEMENT
# ---------------------------------------------------------------------
def add_category(cat_name, description):
    """Adds a new product category."""
    if not cat_name or not cat_name.strip():
        return False, "Category name cannot be empty."
    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(
            "INSERT INTO category (cat_name, description) VALUES (%s, %s)",
            (cat_name.strip(), description.strip())
        )
        con.commit()
        cat_id = cur.lastrowid
        cur.close()
        con.close()
        return True, f"Category '{cat_name}' created with ID #{cat_id}."
    except Error as e:
        if e.errno == 1062:
            return False, f"Category '{cat_name}' already exists."
        return False, f"Database error: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"

def update_category(cat_id, cat_name, description):
    """Updates an existing category."""
    if not cat_name or not cat_name.strip():
        return False, "Category name cannot be empty."
    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(
            "UPDATE category SET cat_name = %s, description = %s WHERE cat_id = %s",
            (cat_name.strip(), description.strip(), int(cat_id))
        )
        con.commit()
        cur.close()
        con.close()
        return True, f"Category #{cat_id} updated successfully."
    except Error as e:
        return False, f"Database error: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"

def delete_category(cat_id):
    """Deletes category, protected by ON DELETE RESTRICT on product."""
    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute("DELETE FROM category WHERE cat_id = %s", (int(cat_id),))
        con.commit()
        cur.close()
        con.close()
        return True, f"Category #{cat_id} deleted successfully."
    except Error as e:
        if e.errno == 1451:
            return False, "Cannot delete category: products still belong to this category. (Foreign Key RESTRICT)"
        return False, f"Database error: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"

# ---------------------------------------------------------------------
# ORDER MANAGEMENT & STATUS UPDATES
# ---------------------------------------------------------------------
def get_all_orders_admin():
    """Fetches all orders with customer details and payment info."""
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT 
                o.order_id,
                o.cust_id,
                c.name AS customer_name,
                c.email AS customer_email,
                DATE_FORMAT(o.order_date, '%Y-%m-%d %H:%i') AS date_formatted,
                o.status,
                o.total_amount,
                o.ship_address,
                p.method AS payment_method,
                p.pay_status
            FROM orders o
            JOIN customer c ON o.cust_id = c.cust_id
            LEFT JOIN payment p ON o.order_id = p.order_id
            ORDER BY o.order_id DESC
            """
        )
        orders = cur.fetchall()
        cur.close()
        con.close()
        return orders
    except Error as e:
        print(f"Error fetching admin orders: {e}")
        return []

def update_order_status(order_id, new_status):
    """
    Updates the status of an order.
    If changed to 'Cancelled', trg_restore_stock will restore stock in product table!
    """
    valid_statuses = ('Placed', 'Shipped', 'Delivered', 'Cancelled')
    if new_status not in valid_statuses:
        return False, f"Invalid status. Must be one of: {', '.join(valid_statuses)}"

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(
            "UPDATE orders SET status = %s WHERE order_id = %s",
            (new_status, int(order_id))
        )
        # If order was COD and now Delivered, mark payment as Paid
        if new_status == 'Delivered':
            cur.execute(
                "UPDATE payment SET pay_status = 'Paid' WHERE order_id = %s AND pay_status = 'Pending'",
                (int(order_id),)
            )

        con.commit()
        cur.close()
        con.close()
        msg = f"Order #{order_id} status updated to '{new_status}'."
        if new_status == 'Cancelled':
            msg += " (Database trigger restored product quantities into inventory!)"
        return True, msg
    except Error as e:
        return False, f"Database error updating order: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"

# ---------------------------------------------------------------------
# ADMIN REPORT QUERIES (Matches Section 5.5 of report)
# ---------------------------------------------------------------------
def get_low_stock_report():
    """
    -- Low-stock products
    SELECT prod_id, prod_name, stock_qty, reorder_level
    FROM product WHERE stock_qty < reorder_level;
    """
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT p.prod_id, p.prod_name, c.cat_name, p.stock_qty, p.reorder_level
            FROM product p
            JOIN category c ON p.cat_id = c.cat_id
            WHERE p.stock_qty < p.reorder_level
            ORDER BY p.stock_qty ASC
            """
        )
        rows = cur.fetchall()
        cur.close()
        con.close()
        return rows
    except Error as e:
        print(f"Error fetching low stock report: {e}")
        return []

def get_sales_by_category_report():
    """
    -- Sales per category (cancelled orders excluded)
    SELECT c.cat_name, SUM(oi.quantity * oi.unit_price) AS sales
    FROM order_item oi JOIN orders o ON oi.order_id = o.order_id
    JOIN product p ON oi.prod_id = p.prod_id
    JOIN category c ON p.cat_id = c.cat_id
    WHERE o.status <> 'Cancelled'
    GROUP BY c.cat_name ORDER BY sales DESC;
    """
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT c.cat_name, 
                   COALESCE(SUM(oi.quantity * oi.unit_price), 0.00) AS sales,
                   COALESCE(SUM(oi.quantity), 0) AS units_sold
            FROM order_item oi 
            JOIN orders o ON oi.order_id = o.order_id
            JOIN product p ON oi.prod_id = p.prod_id
            JOIN category c ON p.cat_id = c.cat_id
            WHERE o.status <> 'Cancelled'
            GROUP BY c.cat_name 
            ORDER BY sales DESC
            """
        )
        rows = cur.fetchall()
        cur.close()
        con.close()
        return rows
    except Error as e:
        print(f"Error fetching sales by category report: {e}")
        return []

def get_top_selling_report():
    """
    -- Top-selling products
    SELECT p.prod_name, SUM(oi.quantity) AS units_sold
    FROM order_item oi JOIN product p ON oi.prod_id = p.prod_id
    JOIN orders o ON o.order_id = oi.order_id
    WHERE o.status <> 'Cancelled'
    GROUP BY p.prod_name ORDER BY units_sold DESC LIMIT 5;
    """
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT p.prod_id, p.prod_name, c.cat_name,
                   SUM(oi.quantity) AS units_sold,
                   SUM(oi.quantity * oi.unit_price) AS revenue
            FROM order_item oi 
            JOIN product p ON oi.prod_id = p.prod_id
            JOIN category c ON p.cat_id = c.cat_id
            JOIN orders o ON o.order_id = oi.order_id
            WHERE o.status <> 'Cancelled'
            GROUP BY p.prod_id, p.prod_name, c.cat_name 
            ORDER BY units_sold DESC 
            LIMIT 5
            """
        )
        rows = cur.fetchall()
        cur.close()
        con.close()
        return rows
    except Error as e:
        print(f"Error fetching top selling report: {e}")
        return []

def get_stock_audit_report():
    """
    -- Stock history written by the trigger
    SELECT * FROM stock_audit ORDER BY changed_on DESC;
    """
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT s.log_id, 
                   COALESCE(p.prod_name, CONCAT('Product #', s.prod_id)) AS prod_name,
                   s.prod_id,
                   s.old_qty, 
                   s.new_qty, 
                   DATE_FORMAT(s.changed_on, '%Y-%m-%d %H:%i:%s') AS changed_on, 
                   s.reason
            FROM stock_audit s
            LEFT JOIN product p ON s.prod_id = p.prod_id
            ORDER BY s.changed_on DESC, s.log_id DESC
            """
        )
        rows = cur.fetchall()
        cur.close()
        con.close()
        return rows
    except Error as e:
        print(f"Error fetching stock audit report: {e}")
        return []
