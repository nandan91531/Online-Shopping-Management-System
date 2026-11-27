from mysql.connector import Error
from db import get_connection

def get_categories():
    """Returns a list of all categories: [(cat_id, cat_name), ...]"""
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute("SELECT cat_id, cat_name, description FROM category ORDER BY cat_name")
        rows = cur.fetchall()
        cur.close()
        con.close()
        return rows
    except Error as e:
        print(f"Error fetching categories: {e}")
        return []

def get_products(category="All", search_text="", sort_by="Price: Low to High"):
    """
    Fetches products matching category and search keyword with calculated average rating.
    Matches Section 5.4.2.
    """
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)

        order_clause = "ORDER BY p.price ASC"
        if sort_by == "Price: High to Low":
            order_clause = "ORDER BY p.price DESC"
        elif sort_by == "Name":
            order_clause = "ORDER BY p.prod_name ASC"
        elif sort_by == "Rating":
            order_clause = "ORDER BY avg_rating DESC, p.price ASC"

        query = f"""
            SELECT 
                p.prod_id, 
                p.prod_name, 
                c.cat_name, 
                p.price,
                p.stock_qty, 
                p.reorder_level,
                ROUND(AVG(r.rating), 1) AS avg_rating,
                COUNT(r.review_id) AS review_count
            FROM product p 
            JOIN category c ON p.cat_id = c.cat_id
            LEFT JOIN review r ON r.prod_id = p.prod_id
            WHERE p.prod_name LIKE %s AND (%s = 'All' OR c.cat_name = %s)
            GROUP BY p.prod_id, p.prod_name, c.cat_name, p.price, p.stock_qty, p.reorder_level
            {order_clause}
        """
        search_param = f"%{search_text.strip()}%"
        cur.execute(query, (search_param, category, category))
        rows = cur.fetchall()
        cur.close()
        con.close()
        return rows
    except Error as e:
        print(f"Error loading products: {e}")
        return []

def get_product_reviews(prod_id):
    """Fetches customer reviews for a given product."""
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT r.review_id, r.rating, r.comment, r.review_date, c.name AS customer_name
            FROM review r
            JOIN customer c ON r.cust_id = c.cust_id
            WHERE r.prod_id = %s
            ORDER BY r.review_date DESC
            """,
            (prod_id,)
        )
        reviews = cur.fetchall()
        cur.close()
        con.close()
        return reviews
    except Error as e:
        print(f"Error fetching reviews: {e}")
        return []
