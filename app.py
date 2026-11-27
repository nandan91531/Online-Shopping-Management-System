from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from decimal import Decimal
import os
import auth
import catalogue
import orders
import admin
from config import load_config
from db import test_connection

app = Flask(__name__)
app.secret_key = "online_shop_vtu_bit_secret_key"

def decimal_serializer(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    return str(obj)

@app.route("/")
def index():
    user = session.get("user")
    is_admin = session.get("is_admin", False)
    return render_template("index.html", user=user, is_admin=is_admin)

@app.route("/api/status")
def db_status():
    ok, msg = test_connection()
    return jsonify({"connected": ok, "message": msg})

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json() or {}
    email = data.get("email", "").strip()
    pwd = data.get("password", "")

    ok, user_or_err, is_admin = auth.login(email, pwd)
    if ok:
        session["user"] = user_or_err
        session["is_admin"] = is_admin
        return jsonify({"success": True, "user": user_or_err, "is_admin": is_admin})
    else:
        return jsonify({"success": False, "message": str(user_or_err)}), 400

@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    phone = data.get("phone", "").strip()
    address = data.get("address", "").strip()
    city = data.get("city", "").strip()
    pwd = data.get("password", "")

    ok, msg = auth.register(name, email, phone, address, city, pwd)
    if ok:
        return jsonify({"success": True, "message": msg})
    else:
        return jsonify({"success": False, "message": msg}), 400

@app.route("/api/logout", methods=["POST", "GET"])
def api_logout():
    session.clear()
    return jsonify({"success": True})

@app.route("/api/categories")
def api_categories():
    cats = catalogue.get_categories()
    return jsonify({"categories": cats})

@app.route("/api/products")
def api_products():
    cat = request.args.get("category", "All")
    kw = request.args.get("search", "")
    sort = request.args.get("sort", "Price: Low to High")
    prods = catalogue.get_products(category=cat, search_text=kw, sort_by=sort)
    # Convert Decimals
    for p in prods:
        p["price"] = float(p["price"])
        if p["avg_rating"] is not None:
            p["avg_rating"] = float(p["avg_rating"])
    return jsonify({"products": prods})

@app.route("/api/products/<int:prod_id>/reviews")
def api_product_reviews(prod_id):
    revs = catalogue.get_product_reviews(prod_id)
    for r in revs:
        r["review_date"] = str(r["review_date"])
    return jsonify({"reviews": revs})

@app.route("/api/orders/checkout", methods=["POST"])
def api_checkout():
    if "user" not in session:
        return jsonify({"success": False, "message": "Please log in first."}), 401

    data = request.get_json() or {}
    cust_id = session["user"]["cust_id"]
    ship_address = data.get("ship_address", "").strip()
    cart_items = data.get("cart", [])
    method = data.get("payment_method", "COD")

    if not cart_items:
        return jsonify({"success": False, "message": "Cart is empty."}), 400

    # Format cart items: (prod_id, qty, unit_price, prod_name)
    cart_tuples = []
    for item in cart_items:
        cart_tuples.append((
            int(item["prod_id"]),
            int(item["qty"]),
            Decimal(str(item["price"])),
            item.get("name", "")
        ))

    ok, msg = orders.place_order(cust_id, ship_address, cart_tuples, method)
    if ok:
        return jsonify({"success": True, "message": msg})
    else:
        # Trigger exception or error
        return jsonify({"success": False, "message": msg}), 400

@app.route("/api/orders/my-orders")
def api_my_orders():
    if "user" not in session:
        return jsonify({"success": False, "message": "Please log in first."}), 401
    cust_id = session["user"]["cust_id"]
    cust_orders = orders.get_customer_orders(cust_id)
    for o in cust_orders:
        o["total_amount"] = float(o["total_amount"])
    return jsonify({"orders": cust_orders})

@app.route("/api/orders/<int:order_id>/items")
def api_order_items(order_id):
    items = orders.get_order_items(order_id)
    for i in items:
        i["unit_price"] = float(i["unit_price"])
        i["line_total"] = float(i["line_total"])
    return jsonify({"items": items})

@app.route("/api/orders/<int:order_id>/cancel", methods=["POST"])
def api_cancel_order(order_id):
    if "user" not in session:
        return jsonify({"success": False, "message": "Please log in first."}), 401
    cust_id = session["user"]["cust_id"]
    ok, msg = orders.cancel_order(order_id, cust_id)
    if ok:
        return jsonify({"success": True, "message": msg})
    else:
        return jsonify({"success": False, "message": msg}), 400

@app.route("/api/reviews", methods=["POST"])
def api_add_review():
    if "user" not in session:
        return jsonify({"success": False, "message": "Please log in first."}), 401
    cust_id = session["user"]["cust_id"]
    data = request.get_json() or {}
    prod_id = int(data.get("prod_id", 0))
    rating = int(data.get("rating", 5))
    comment = data.get("comment", "").strip()

    ok, msg = orders.add_review(cust_id, prod_id, rating, comment)
    if ok:
        return jsonify({"success": True, "message": msg})
    else:
        return jsonify({"success": False, "message": msg}), 400

# ---------------------------------------------------------------------
# ADMIN API ROUTES
# ---------------------------------------------------------------------
@app.route("/api/admin/products", methods=["GET", "POST"])
def api_admin_products():
    if not session.get("is_admin"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    if request.method == "POST":
        data = request.get_json() or {}
        ok, msg = admin.add_product(
            data.get("name"),
            data.get("cat_id"),
            data.get("price"),
            data.get("stock"),
            data.get("reorder")
        )
        return jsonify({"success": ok, "message": msg}), (200 if ok else 400)

    products = admin.get_all_products_admin()
    for p in products:
        p["price"] = float(p["price"])
    return jsonify({"products": products})

@app.route("/api/admin/products/<int:prod_id>", methods=["PUT", "DELETE"])
def api_admin_product_detail(prod_id):
    if not session.get("is_admin"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    if request.method == "DELETE":
        ok, msg = admin.delete_product(prod_id)
        return jsonify({"success": ok, "message": msg}), (200 if ok else 400)

    data = request.get_json() or {}
    ok, msg = admin.update_product(
        prod_id,
        data.get("name"),
        data.get("cat_id"),
        data.get("price"),
        data.get("stock"),
        data.get("reorder")
    )
    return jsonify({"success": ok, "message": msg}), (200 if ok else 400)

@app.route("/api/admin/products/<int:prod_id>/stock", methods=["POST"])
def api_admin_update_stock(prod_id):
    if not session.get("is_admin"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    data = request.get_json() or {}
    new_stock = data.get("stock")
    ok, msg = admin.update_product_stock(prod_id, new_stock)
    return jsonify({"success": ok, "message": msg}), (200 if ok else 400)

@app.route("/api/admin/categories", methods=["GET", "POST"])
def api_admin_categories():
    if not session.get("is_admin"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    if request.method == "POST":
        data = request.get_json() or {}
        ok, msg = admin.add_category(data.get("name"), data.get("description", ""))
        return jsonify({"success": ok, "message": msg}), (200 if ok else 400)

    cats = catalogue.get_categories()
    return jsonify({"categories": cats})

@app.route("/api/admin/categories/<int:cat_id>", methods=["PUT", "DELETE"])
def api_admin_category_detail(cat_id):
    if not session.get("is_admin"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    if request.method == "DELETE":
        ok, msg = admin.delete_category(cat_id)
        return jsonify({"success": ok, "message": msg}), (200 if ok else 400)

    data = request.get_json() or {}
    ok, msg = admin.update_category(cat_id, data.get("name"), data.get("description", ""))
    return jsonify({"success": ok, "message": msg}), (200 if ok else 400)

@app.route("/api/admin/orders")
def api_admin_orders():
    if not session.get("is_admin"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    all_orders = admin.get_all_orders_admin()
    for o in all_orders:
        o["total_amount"] = float(o["total_amount"])
    return jsonify({"orders": all_orders})

@app.route("/api/admin/orders/<int:order_id>/status", methods=["POST"])
def api_admin_update_order_status(order_id):
    if not session.get("is_admin"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    data = request.get_json() or {}
    new_status = data.get("status")
    ok, msg = admin.update_order_status(order_id, new_status)
    return jsonify({"success": ok, "message": msg}), (200 if ok else 400)

@app.route("/api/admin/reports/<report_type>")
def api_admin_reports(report_type):
    if not session.get("is_admin"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    if report_type == "low_stock":
        rows = admin.get_low_stock_report()
        return jsonify({"type": "low_stock", "data": rows})
    elif report_type == "sales_by_category":
        rows = admin.get_sales_by_category_report()
        for r in rows:
            r["sales"] = float(r["sales"])
            r["units_sold"] = int(r["units_sold"])
        return jsonify({"type": "sales_by_category", "data": rows})
    elif report_type == "top_selling":
        rows = admin.get_top_selling_report()
        for r in rows:
            r["revenue"] = float(r["revenue"])
            r["units_sold"] = int(r["units_sold"])
        return jsonify({"type": "top_selling", "data": rows})
    elif report_type == "stock_audit":
        rows = admin.get_stock_audit_report()
        return jsonify({"type": "stock_audit", "data": rows})
    else:
        return jsonify({"success": False, "message": "Unknown report type"}), 400

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
