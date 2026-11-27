from decimal import Decimal
from mysql.connector import Error
from db import get_connection

def place_order(cust_id, ship_address, cart, payment_method="COD"):
    """
    Places an order inside a strict database transaction.
    cart is a list of tuples: [(prod_id, qty, unit_price, prod_name), ...]
    Fires trg_check_stock and trg_reduce_stock.
    Rolls back automatically on error (such as insufficient stock).
    Matches Section 5.4.3.
    """
    if not cart:
        return False, "Cart is empty."
    if not ship_address or not ship_address.strip():
        return False, "Shipping address is required."

    con = None
    try:
        con = get_connection()
        cur = con.cursor()
        con.start_transaction()

        # 1. Insert order record
        cur.execute(
            """
            INSERT INTO orders (cust_id, ship_address)
            VALUES (%s, %s)
            """,
            (cust_id, ship_address.strip())
        )
        order_id = cur.lastrowid
        total_amount = Decimal("0.00")

        # 2. Insert each item into order_item (database triggers fire here)
        for item in cart:
            prod_id = item[0]
            qty = int(item[1])
            unit_price = Decimal(str(item[2]))

            # trg_check_stock will validate stock_qty >= qty
            # trg_reduce_stock will decrement stock_qty
            # trg_stock_audit will log stock movement
            cur.execute(
                """
                INSERT INTO order_item (order_id, prod_id, quantity, unit_price)
                VALUES (%s, %s, %s, %s)
                """,
                (order_id, prod_id, qty, unit_price)
            )
            total_amount += qty * unit_price

        # 3. Update the calculated total order amount
        cur.execute(
            """
            UPDATE orders 
            SET total_amount = %s 
            WHERE order_id = %s
            """,
            (total_amount, order_id)
        )

        # 4. Insert payment record (Pending for COD, Paid for online methods)
        pay_status = "Pending" if payment_method == "COD" else "Paid"
        cur.execute(
            """
            INSERT INTO payment (order_id, amount, method, pay_status)
            VALUES (%s, %s, %s, %s)
            """,
            (order_id, total_amount, payment_method, pay_status)
        )

        con.commit()
        cur.close()
        con.close()
        return True, f"Order #{order_id} placed successfully! Total: Rs. {total_amount:.2f} ({payment_method} - {pay_status})"

    except Error as e:
        if con and con.is_connected():
            con.rollback()
            con.close()
        # If trigger threw SQLSTATE 45000, message is "Insufficient stock for this product"
        return False, f"Order failed: {e.msg}"
    except Exception as ex:
        if con and con.is_connected():
            con.rollback()
            con.close()
        return False, f"An unexpected error occurred: {str(ex)}"

def get_customer_orders(cust_id):
    """
    Fetches all orders placed by the specified customer.
    Matches Section 3.2.4 & Fig 3.5.
    """
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT 
                o.order_id,
                DATE_FORMAT(o.order_date, '%d-%m-%Y %H:%i') AS date_formatted,
                o.total_amount,
                o.status,
                p.method AS payment_method,
                p.pay_status,
                o.ship_address
            FROM orders o
            LEFT JOIN payment p ON o.order_id = p.order_id
            WHERE o.cust_id = %s
            ORDER BY o.order_date DESC
            """,
            (cust_id,)
        )
        orders = cur.fetchall()
        cur.close()
        con.close()
        return orders
    except Error as e:
        print(f"Error fetching orders: {e}")
        return []

def get_order_items(order_id):
    """Fetches line items for a specific order."""
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT 
                oi.prod_id,
                p.prod_name,
                c.cat_name,
                oi.quantity,
                oi.unit_price,
                (oi.quantity * oi.unit_price) AS line_total
            FROM order_item oi
            JOIN product p ON oi.prod_id = p.prod_id
            JOIN category c ON p.cat_id = c.cat_id
            WHERE oi.order_id = %s
            ORDER BY p.prod_name
            """,
            (order_id,)
        )
        items = cur.fetchall()
        cur.close()
        con.close()
        return items
    except Error as e:
        print(f"Error fetching order items: {e}")
        return []

def cancel_order(order_id, cust_id):
    """
    Cancels an order if it is in 'Placed' status.
    Database trigger 'trg_restore_stock' restores the inventory automatically!
    Matches Section 5.4.4.
    """
    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(
            """
            UPDATE orders 
            SET status = 'Cancelled'
            WHERE order_id = %s AND cust_id = %s AND status = 'Placed'
            """,
            (order_id, cust_id)
        )
        rowcount = cur.rowcount
        con.commit()
        cur.close()
        con.close()

        if rowcount > 0:
            return True, f"Order #{order_id} has been cancelled. Stock has been restored by database trigger!"
        else:
            return False, f"Could not cancel Order #{order_id}. Only orders in 'Placed' status can be cancelled."
    except Error as e:
        return False, f"Database error during order cancellation: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"

def add_review(cust_id, prod_id, rating, comment):
    """
    Submits a review if the customer has a 'Delivered' order containing the product.
    Matches Section 5.4.4.
    """
    try:
        rating_int = int(rating)
        if not (1 <= rating_int <= 5):
            return False, "Rating must be an integer between 1 and 5."

        con = get_connection()
        cur = con.cursor()
        cur.execute(
            """
            INSERT INTO review (cust_id, prod_id, rating, comment)
            SELECT %s, %s, %s, %s 
            FROM DUAL 
            WHERE EXISTS (
                SELECT 1 
                FROM orders o 
                JOIN order_item i ON o.order_id = i.order_id 
                WHERE o.cust_id = %s 
                  AND i.prod_id = %s 
                  AND o.status = 'Delivered'
            )
            """,
            (cust_id, prod_id, rating_int, comment.strip(), cust_id, prod_id)
        )
        rowcount = cur.rowcount
        con.commit()
        cur.close()
        con.close()

        if rowcount > 0:
            return True, "Thank you! Your review has been submitted successfully."
        else:
            return False, "You can only write a review for products that have been delivered to you."
    except Error as e:
        return False, f"Database error: {e.msg}"
    except Exception as ex:
        return False, f"Error: {str(ex)}"