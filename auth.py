import hashlib
from mysql.connector import Error
from db import get_connection
from config import load_config

def hash_pw(password: str) -> str:
    """Returns the SHA-256 hash of the plain-text password."""
    if not password:
        return ""
    return hashlib.sha256(password.strip().encode("utf-8")).hexdigest()

def register(name, email, phone, address, city, password):
    """
    Registers a new customer.
    Enforces required fields, hashes password, and handles UNIQUE constraint.
    """
    if not (name and email and phone and address and city and password):
        return False, "All fields are required!"

    name = name.strip()
    email = email.strip()
    phone = phone.strip()
    address = address.strip()
    city = city.strip()

    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute(
            """
            INSERT INTO customer (name, email, phone, address, city, password_hash)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (name, email, phone, address, city, hash_pw(password))
        )
        con.commit()
        cust_id = cur.lastrowid
        cur.close()
        con.close()
        return True, f"Registration successful! Customer ID: {cust_id}"
    except Error as e:
        if e.errno == 1062:  # ER_DUP_ENTRY
            return False, f"Email '{email}' is already registered. Please login instead."
        return False, f"Registration failed: {e.msg}"
    except Exception as ex:
        return False, f"An error occurred: {str(ex)}"

def login(email, password):
    """
    Validates user credentials against customer table.
    Returns: (success: bool, user_dict_or_error_msg, is_admin: bool)
    """
    if not email or not password:
        return False, "Email and password are required.", False

    email = email.strip()
    hashed = hash_pw(password)
    cfg = load_config()
    admin_email = cfg.get("admin_email", "admin@shop.com").lower()

    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)
        cur.execute(
            """
            SELECT cust_id, name, email, phone, address, city
            FROM customer
            WHERE email = %s AND password_hash = %s
            """,
            (email, hashed)
        )
        user = cur.fetchone()
        cur.close()
        con.close()

        if user:
            is_admin = (user["email"].lower() == admin_email)
            return True, user, is_admin
        else:
            return False, "Invalid email or password.", False
    except Error as e:
        return False, f"Database error during login: {e.msg}", False
    except Exception as ex:
        return False, f"Connection error: {str(ex)}", False
