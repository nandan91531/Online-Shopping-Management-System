"""
setup_database.py
Automated database setup script for Online Shopping Management System.
Authors: Aditi B (1BI23EC007), Nandan Sharma (1BI23EC093)
Bangalore Institute of Technology, Bengaluru
"""

import sys
import argparse
from config import load_config, save_config
from db import test_connection, init_database, get_connection

def main():
    parser = argparse.ArgumentParser(description="Initialize Online Shopping Management System Database")
    parser.add_argument("--host", help="MySQL Host (default: localhost)")
    parser.add_argument("--port", type=int, help="MySQL Port (default: 3306)")
    parser.add_argument("--user", help="MySQL User (default: root)")
    parser.add_argument("--password", help="MySQL Password")
    parser.add_argument("--database", help="MySQL Database name (default: online_shop)")

    args = parser.parse_args()
    cfg = load_config()

    if args.host:
        cfg["host"] = args.host
    if args.port:
        cfg["port"] = args.port
    if args.user:
        cfg["user"] = args.user
    if args.password is not None:
        cfg["password"] = args.password
    if args.database:
        cfg["database"] = args.database

    save_config(cfg)

    print("=" * 65)
    print("ONLINE SHOPPING MANAGEMENT SYSTEM - DATABASE INITIALIZER")
    print("Bangalore Institute of Technology - Dept. of CS&E / ECE")
    print(f"Connecting to MySQL on {cfg['host']}:{cfg['port']} as user '{cfg['user']}'...")
    print("=" * 65)

    ok, msg = test_connection()
    if not ok:
        print(f"[!] ERROR: {msg}")
        print("\nPlease check your MySQL Server:")
        print("  1. Is MySQL Server running?")
        print("  2. Are the host, user, and password correct in db_config.json?")
        print("\nYou can re-run with credentials:")
        print("  python setup_database.py --user root --password your_password")
        sys.exit(1)

    print("[+] MySQL Server connection verified successfully.")
    print("[*] Running schema.sql (tables, constraints, triggers)...")
    print("[*] Running seed_data.sql (sample categories, products, orders, reviews)...")

    init_ok, init_msg = init_database()
    if not init_ok:
        print(f"[!] SETUP FAILED:\n{init_msg}")
        sys.exit(1)

    print(f"[+] {init_msg}")

    # Verify tables and triggers
    try:
        con = get_connection()
        cur = con.cursor()
        cur.execute("SHOW TABLES")
        tables = [t[0] for t in cur.fetchall()]
        print(f"[+] Tables created ({len(tables)}): {', '.join(tables)}")

        cur.execute("SHOW TRIGGERS")
        triggers = [t[0] for t in cur.fetchall()]
        print(f"[+] Triggers active ({len(triggers)}): {', '.join(triggers)}")

        cur.execute("SELECT COUNT(*) FROM product")
        prod_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM customer")
        cust_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM orders")
        order_count = cur.fetchone()[0]
        print(f"[+] Seed verification: {prod_count} products, {cust_count} customers, {order_count} orders ready.")

        cur.close()
        con.close()
    except Exception as e:
        print(f"[*] Note during verification: {e}")

    print("=" * 65)
    print("SETUP COMPLETE! You can now start the application with:")
    print("  python main.py")
    print("=" * 65)

if __name__ == "__main__":
    main()
