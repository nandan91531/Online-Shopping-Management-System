"""
Online Shopping Management System
DBMS Mini Project - Bangalore Institute of Technology (BIT)
Authors: Aditi B (1BI23EC007), Nandan Sharma (1BI23EC093)
Front-End: Python 3 (Tkinter / ttk)
Back-End: MySQL 8.0 (InnoDB) with Triggers & Transactions
"""

import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal
import os

from config import load_config, save_config
from db import test_connection, init_database, get_connection
import auth
import catalogue
import orders
import admin

# ---------------------------------------------------------------------
# UI PALETTE & STYLING
# ---------------------------------------------------------------------
COLOR_PRIMARY = "#1E3A8A"      # BIT Deep Blue
COLOR_PRIMARY_DARK = "#172554"
COLOR_SECONDARY = "#0284C7"    # Ocean Blue
COLOR_ACCENT = "#2563EB"
COLOR_BG = "#F8FAFC"           # Light slate background
COLOR_CARD = "#FFFFFF"         # Pure white cards
COLOR_TEXT = "#0F172A"         # Dark slate text
COLOR_MUTED = "#64748B"        # Gray muted text
COLOR_BORDER = "#CBD5E1"       # Light gray borders
COLOR_SUCCESS = "#16A34A"      # Green
COLOR_WARNING = "#D97706"      # Amber
COLOR_DANGER = "#DC2626"       # Red

FONT_TITLE = ("Segoe UI", 16, "bold")
FONT_SUBTITLE = ("Segoe UI", 12, "bold")
FONT_HEAD = ("Segoe UI", 10, "bold")
FONT_REGULAR = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 9)
FONT_BUTTON = ("Segoe UI", 10, "bold")

def apply_global_styles(root):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure(".", background=COLOR_BG, foreground=COLOR_TEXT, font=FONT_REGULAR)
    style.configure("TFrame", background=COLOR_BG)
    style.configure("Card.TFrame", background=COLOR_CARD, relief="groove")
    style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT, font=FONT_REGULAR)
    style.configure("Card.TLabel", background=COLOR_CARD, foreground=COLOR_TEXT, font=FONT_REGULAR)
    style.configure("Header.TLabel", font=FONT_TITLE, foreground=COLOR_PRIMARY, background=COLOR_BG)
    style.configure("Subhead.TLabel", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY, background=COLOR_BG)
    style.configure("Muted.TLabel", font=FONT_SMALL, foreground=COLOR_MUTED, background=COLOR_BG)

    style.configure("Primary.TButton", font=FONT_BUTTON, background=COLOR_PRIMARY, foreground="#FFFFFF")
    style.map("Primary.TButton",
              background=[("active", COLOR_PRIMARY_DARK), ("pressed", COLOR_PRIMARY_DARK)])

    style.configure("Secondary.TButton", font=FONT_BUTTON, background=COLOR_SECONDARY, foreground="#FFFFFF")
    style.map("Secondary.TButton",
              background=[("active", "#0369A1"), ("pressed", "#0369A1")])

    style.configure("Danger.TButton", font=FONT_BUTTON, background=COLOR_DANGER, foreground="#FFFFFF")
    style.map("Danger.TButton",
              background=[("active", "#B91C1C"), ("pressed", "#B91C1C")])

    style.configure("Success.TButton", font=FONT_BUTTON, background=COLOR_SUCCESS, foreground="#FFFFFF")
    style.map("Success.TButton",
              background=[("active", "#15803D"), ("pressed", "#15803D")])

    # Treeview Styling
    style.configure("Treeview",
                    background="#FFFFFF",
                    foreground=COLOR_TEXT,
                    rowheight=26,
                    fieldbackground="#FFFFFF",
                    font=FONT_REGULAR)
    style.configure("Treeview.Heading",
                    background="#E2E8F0",
                    foreground=COLOR_PRIMARY_DARK,
                    font=FONT_HEAD,
                    padding=5)
    style.map("Treeview", background=[("selected", "#DBEAFE")], foreground=[("selected", "#1E3A8A")])


# ---------------------------------------------------------------------
# DIALOG: DATABASE CONFIGURATION & INITIALIZER
# ---------------------------------------------------------------------
class DBConfigDialog(tk.Toplevel):
    def __init__(self, parent, on_success_callback=None):
        super().__init__(parent)
        self.title("MySQL Database Connection Settings")
        self.geometry("480x440")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.on_success_callback = on_success_callback

        cfg = load_config()

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="MySQL Server Configuration", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(pady=(0, 10))
        ttk.Label(frame, text="Configure your local MySQL Server settings and initialize the database schema.",
                  font=FONT_SMALL, foreground=COLOR_MUTED, wraplength=420).pack(pady=(0, 15))

        form_frame = ttk.Frame(frame)
        form_frame.pack(fill="x", pady=5)

        fields = [
            ("Host:", "host", cfg.get("host", "localhost")),
            ("Port:", "port", str(cfg.get("port", 3306))),
            ("User:", "user", cfg.get("user", "root")),
            ("Password:", "password", cfg.get("password", "password")),
            ("Database:", "database", cfg.get("database", "online_shop"))
        ]

        self.entries = {}
        for idx, (label_text, key, val) in enumerate(fields):
            ttk.Label(form_frame, text=label_text, font=FONT_HEAD).grid(row=idx, column=0, sticky="w", pady=4, padx=(0, 10))
            show_char = "*" if key == "password" else ""
            ent = ttk.Entry(form_frame, width=32, show=show_char)
            ent.insert(0, val)
            ent.grid(row=idx, column=1, sticky="ew", pady=4)
            self.entries[key] = ent

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", pady=15)

        ttk.Button(btn_frame, text="Test Connection", command=self.test_conn).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Initialize / Reset DB", style="Secondary.TButton", command=self.run_init).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Save & Close", style="Primary.TButton", command=self.save_and_close).pack(side="right", padx=5)

        self.status_lbl = ttk.Label(frame, text="", font=FONT_SMALL)
        self.status_lbl.pack(pady=10)

    def get_values(self):
        return {
            "host": self.entries["host"].get().strip(),
            "port": int(self.entries["port"].get().strip() or "3306"),
            "user": self.entries["user"].get().strip(),
            "password": self.entries["password"].get(),
            "database": self.entries["database"].get().strip(),
            "admin_email": "admin@shop.com"
        }

    def test_conn(self):
        cfg = self.get_values()
        save_config(cfg)
        self.status_lbl.config(text="Testing connection...", foreground=COLOR_TEXT)
        self.update_idletasks()

        ok, msg = test_connection()
        if ok:
            self.status_lbl.config(text="MySQL connection successful!", foreground=COLOR_SUCCESS)
            messagebox.showinfo("Success", "Successfully connected to MySQL Server!", parent=self)
        else:
            self.status_lbl.config(text=f"Connection failed: {msg}", foreground=COLOR_DANGER)
            messagebox.showerror("Connection Error", msg, parent=self)

    def run_init(self):
        cfg = self.get_values()
        save_config(cfg)
        if not messagebox.askyesno("Confirm Initialization",
                                   "This will recreate the 'online_shop' database, 8 tables, 4 triggers, and seed sample data.\n\nContinue?",
                                   parent=self):
            return

        self.status_lbl.config(text="Initializing database & triggers...", foreground=COLOR_TEXT)
        self.update_idletasks()

        ok, msg = init_database()
        if ok:
            self.status_lbl.config(text="Database initialized successfully!", foreground=COLOR_SUCCESS)
            messagebox.showinfo("Database Initialized", msg, parent=self)
            if self.on_success_callback:
                self.on_success_callback()
        else:
            self.status_lbl.config(text="Initialization failed.", foreground=COLOR_DANGER)
            messagebox.showerror("Initialization Error", msg, parent=self)

    def save_and_close(self):
        cfg = self.get_values()
        save_config(cfg)
        if self.on_success_callback:
            self.on_success_callback()
        self.destroy()


# ---------------------------------------------------------------------
# DIALOG: WRITE PRODUCT REVIEW (Section 4.7 & 5.4.4)
# ---------------------------------------------------------------------
class WriteReviewDialog(tk.Toplevel):
    def __init__(self, parent, cust_id, prod_id, prod_name, on_review_submitted=None):
        super().__init__(parent)
        self.title("Write Product Review")
        self.geometry("450x380")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.cust_id = cust_id
        self.prod_id = prod_id
        self.on_review_submitted = on_review_submitted

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Customer Product Review", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(anchor="w", pady=(0, 5))
        ttk.Label(frame, text=f"Product: {prod_name} (ID #{prod_id})", font=FONT_HEAD).pack(anchor="w", pady=(0, 10))

        ttk.Label(frame, text="* Note: Reviews can only be submitted for products from orders marked as 'Delivered'.",
                  font=FONT_SMALL, foreground=COLOR_MUTED, wraplength=400).pack(anchor="w", pady=(0, 15))

        rating_frame = ttk.Frame(frame)
        rating_frame.pack(fill="x", pady=5)
        ttk.Label(rating_frame, text="Rating (1 to 5 Stars):", font=FONT_HEAD).pack(side="left")
        self.rating_cb = ttk.Combobox(rating_frame, values=["5 - Excellent", "4 - Very Good", "3 - Average", "2 - Poor", "1 - Terrible"], state="readonly", width=18)
        self.rating_cb.set("5 - Excellent")
        self.rating_cb.pack(side="left", padx=10)

        ttk.Label(frame, text="Your Comments / Feedback:", font=FONT_HEAD).pack(anchor="w", pady=(10, 4))
        self.comment_txt = tk.Text(frame, height=5, width=45, font=FONT_REGULAR, relief="solid", borderwidth=1)
        self.comment_txt.pack(fill="x", pady=5)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", pady=15)
        ttk.Button(btn_frame, text="Submit Review", style="Primary.TButton", command=self.submit).pack(side="right", padx=5)
        ttk.Button(btn_frame, text="Cancel", command=self.destroy).pack(side="right")

    def submit(self):
        val = self.rating_cb.get().split()[0]
        try:
            rating = int(val)
        except ValueError:
            rating = 5

        comment = self.comment_txt.get("1.0", "end").strip()
        if not comment:
            messagebox.showwarning("Validation", "Please enter a comment for your review.", parent=self)
            return

        ok, msg = orders.add_review(self.cust_id, self.prod_id, rating, comment)
        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            if self.on_review_submitted:
                self.on_review_submitted()
            self.destroy()
        else:
            messagebox.showerror("Review Restriction", msg, parent=self)


# ---------------------------------------------------------------------
# DIALOG: VIEW ORDER ITEMS
# ---------------------------------------------------------------------
class OrderItemsDialog(tk.Toplevel):
    def __init__(self, parent, order_id):
        super().__init__(parent)
        self.title(f"Items in Order #{order_id}")
        self.geometry("600x380")
        self.transient(parent)
        self.grab_set()

        frame = ttk.Frame(self, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=f"Order Line Items for Order #{order_id}", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(anchor="w", pady=(0, 10))

        cols = ("prod_id", "prod_name", "category", "quantity", "unit_price", "line_total")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)

        self.tree.heading("prod_id", text="Item ID")
        self.tree.heading("prod_name", text="Product Name")
        self.tree.heading("category", text="Category")
        self.tree.heading("quantity", text="Quantity")
        self.tree.heading("unit_price", text="Unit Price (Rs.)")
        self.tree.heading("line_total", text="Total (Rs.)")

        self.tree.column("prod_id", width=60, anchor="center")
        self.tree.column("prod_name", width=200, anchor="w")
        self.tree.column("category", width=100, anchor="center")
        self.tree.column("quantity", width=70, anchor="center")
        self.tree.column("unit_price", width=100, anchor="e")
        self.tree.column("line_total", width=100, anchor="e")

        self.tree.pack(fill="both", expand=True, pady=5)

        items = orders.get_order_items(order_id)
        grand_total = Decimal("0.00")
        for item in items:
            self.tree.insert("", "end", values=(
                item["prod_id"],
                item["prod_name"],
                item["cat_name"],
                item["quantity"],
                f"{item['unit_price']:.2f}",
                f"{item['line_total']:.2f}"
            ))
            grand_total += Decimal(str(item["line_total"]))

        ttk.Label(frame, text=f"Grand Total: Rs. {grand_total:.2f}", font=FONT_HEAD, foreground=COLOR_PRIMARY).pack(anchor="e", pady=8)
        ttk.Button(frame, text="Close", command=self.destroy).pack(anchor="e")


# ---------------------------------------------------------------------
# DIALOG: CART AND CHECKOUT (Section 3.2.3, Fig 3.4)
# ---------------------------------------------------------------------
class CartCheckoutDialog(tk.Toplevel):
    def __init__(self, parent, customer, cart, on_order_placed_callback=None):
        super().__init__(parent)
        self.title("Customer Window - Cart and Checkout")
        self.geometry("700x520")
        self.transient(parent)
        self.grab_set()

        self.customer = customer
        self.cart = cart  # list of [prod_id, name, qty, price]
        self.on_order_placed_callback = on_order_placed_callback

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="YOUR CART", font=FONT_TITLE, foreground=COLOR_PRIMARY).pack(anchor="w", pady=(0, 10))

        cols = ("Product", "Quantity", "Unit price", "Amount")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=7)
        self.tree.heading("Product", text="Product")
        self.tree.heading("Quantity", text="Quantity")
        self.tree.heading("Unit price", text="Unit Price (Rs.)")
        self.tree.heading("Amount", text="Amount (Rs.)")

        self.tree.column("Product", width=280, anchor="w")
        self.tree.column("Quantity", width=80, anchor="center")
        self.tree.column("Unit price", width=120, anchor="e")
        self.tree.column("Amount", width=120, anchor="e")
        self.tree.pack(fill="x", pady=5)

        # Checkout inputs frame
        details_frame = ttk.LabelFrame(frame, text="Order & Payment Details", padding=15)
        details_frame.pack(fill="x", pady=15)

        ttk.Label(details_frame, text="Ship to:", font=FONT_HEAD).grid(row=0, column=0, sticky="w", pady=5)
        default_addr = f"{customer.get('address', '')}, {customer.get('city', '')}".strip(", ")
        self.ship_entry = ttk.Entry(details_frame, width=45)
        self.ship_entry.insert(0, default_addr)
        self.ship_entry.grid(row=0, column=1, sticky="w", pady=5, padx=10)

        self.total_label = ttk.Label(details_frame, text="Total: Rs. 0.00", font=FONT_TITLE, foreground=COLOR_PRIMARY)
        self.total_label.grid(row=0, column=2, sticky="e", padx=10)

        ttk.Label(details_frame, text="Payment:", font=FONT_HEAD).grid(row=1, column=0, sticky="w", pady=5)
        self.pay_cb = ttk.Combobox(details_frame, values=["COD", "UPI", "Card", "NetBanking"], state="readonly", width=18)
        self.pay_cb.set("UPI")
        self.pay_cb.grid(row=1, column=1, sticky="w", pady=5, padx=10)

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill="x", pady=10)

        ttk.Button(btn_row, text="Remove Selected Item", style="Danger.TButton", command=self.remove_item).pack(side="left")
        ttk.Button(btn_row, text="Clear Cart", command=self.clear_cart).pack(side="left", padx=10)

        ttk.Button(btn_row, text="Place Order and Pay", style="Primary.TButton", command=self.place_order).pack(side="right")

        ttk.Label(frame, text="* Stock is validated by the database when the order is placed.",
                  font=FONT_SMALL, foreground=COLOR_MUTED).pack(anchor="w", pady=5)

        self.refresh_cart_view()

    def refresh_cart_view(self):
        self.tree.delete(*self.tree.get_children())
        total = Decimal("0.00")
        for item in self.cart:
            prod_id, name, qty, price = item
            amount = Decimal(str(qty)) * Decimal(str(price))
            total += amount
            self.tree.insert("", "end", iid=str(prod_id), values=(name, qty, f"{price:.2f}", f"{amount:.2f}"))

        self.total_label.config(text=f"Total: Rs. {total:.2f}")

    def remove_item(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection", "Please select an item to remove.", parent=self)
            return
        prod_id = int(selected[0])
        self.cart[:] = [item for item in self.cart if item[0] != prod_id]
        self.refresh_cart_view()

    def clear_cart(self):
        if not self.cart:
            return
        if messagebox.askyesno("Clear Cart", "Are you sure you want to remove all items from your cart?", parent=self):
            self.cart.clear()
            self.refresh_cart_view()

    def place_order(self):
        if not self.cart:
            messagebox.showwarning("Empty Cart", "Your cart is empty! Add products before placing an order.", parent=self)
            return

        address = self.ship_entry.get().strip()
        if not address:
            messagebox.showwarning("Missing Address", "Please provide a shipping address.", parent=self)
            return

        method = self.pay_cb.get()

        # Build order tuples: (prod_id, qty, unit_price, prod_name)
        cart_tuples = [(item[0], item[2], item[3], item[1]) for item in self.cart]

        ok, msg = orders.place_order(self.customer["cust_id"], address, cart_tuples, method)
        if ok:
            messagebox.showinfo("Order Confirmed", msg, parent=self)
            self.cart.clear()
            if self.on_order_placed_callback:
                self.on_order_placed_callback()
            self.destroy()
        else:
            # Displays database trigger error (e.g. 'Insufficient stock for this product')
            messagebox.showerror("Order Failed", msg, parent=self)


# ---------------------------------------------------------------------
# WINDOW: CUSTOMER ORDER HISTORY (Section 3.2.4, Fig 3.5)
# ---------------------------------------------------------------------
class CustomerOrdersWindow(tk.Toplevel):
    def __init__(self, parent, customer, on_update_callback=None):
        super().__init__(parent)
        self.title("Customer Window - My Orders")
        self.geometry("820x460")
        self.transient(parent)
        self.grab_set()

        self.customer = customer
        self.on_update_callback = on_update_callback

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="ORDER HISTORY", font=FONT_TITLE, foreground=COLOR_PRIMARY).pack(anchor="w", pady=(0, 10))

        cols = ("order_id", "date", "amount", "status", "payment", "pay_status")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings", height=10)
        self.tree.heading("order_id", text="Order")
        self.tree.heading("date", text="Date")
        self.tree.heading("amount", text="Amount (Rs.)")
        self.tree.heading("status", text="Status")
        self.tree.heading("payment", text="Payment")
        self.tree.heading("pay_status", text="Pay status")

        self.tree.column("order_id", width=90, anchor="center")
        self.tree.column("date", width=140, anchor="center")
        self.tree.column("amount", width=110, anchor="e")
        self.tree.column("status", width=100, anchor="center")
        self.tree.column("payment", width=100, anchor="center")
        self.tree.column("pay_status", width=100, anchor="center")
        self.tree.pack(fill="both", expand=True, pady=5)

        # Tags for colored status badges
        self.tree.tag_configure("Placed", foreground="#1D4ED8")
        self.tree.tag_configure("Shipped", foreground="#D97706")
        self.tree.tag_configure("Delivered", foreground="#15803D")
        self.tree.tag_configure("Cancelled", foreground="#DC2626")

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill="x", pady=10)

        ttk.Button(btn_row, text="View Items", command=self.view_items).pack(side="left", padx=5)
        ttk.Button(btn_row, text="Cancel Selected Order", style="Danger.TButton", command=self.cancel_selected).pack(side="left", padx=5)
        ttk.Button(btn_row, text="Refresh", command=self.load_orders).pack(side="left", padx=5)
        ttk.Button(btn_row, text="Close", command=self.destroy).pack(side="right")

        ttk.Label(frame, text="* Only orders with status Placed can be cancelled. Cancelling automatically restores stock via database trigger.",
                  font=FONT_SMALL, foreground=COLOR_MUTED).pack(anchor="w")

        self.load_orders()

    def load_orders(self):
        self.tree.delete(*self.tree.get_children())
        rows = orders.get_customer_orders(self.customer["cust_id"])
        for r in rows:
            st = r["status"]
            self.tree.insert("", "end", iid=str(r["order_id"]), values=(
                r["order_id"],
                r["date_formatted"],
                f"{r['total_amount']:.2f}",
                st,
                r["payment_method"] or "N/A",
                r["pay_status"] or "Pending"
            ), tags=(st,))

    def view_items(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection", "Please select an order to view items.", parent=self)
            return
        order_id = int(selected[0])
        OrderItemsDialog(self, order_id)

    def cancel_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection", "Please select an order to cancel.", parent=self)
            return
        order_id = int(selected[0])
        if not messagebox.askyesno("Confirm Cancellation",
                                   f"Are you sure you want to cancel Order #{order_id}?\n\nThis will trigger 'trg_restore_stock' and automatically return ordered items back to stock.",
                                   parent=self):
            return

        ok, msg = orders.cancel_order(order_id, self.customer["cust_id"])
        if ok:
            messagebox.showinfo("Order Cancelled", msg, parent=self)
            self.load_orders()
            if self.on_update_callback:
                self.on_update_callback()
        else:
            messagebox.showerror("Cancellation Failed", msg, parent=self)


# ---------------------------------------------------------------------
# WINDOW: CUSTOMER PRODUCT CATALOGUE (Section 3.2.2, Fig 3.3)
# ---------------------------------------------------------------------
class CustomerWindow(tk.Toplevel):
    def __init__(self, parent, customer, on_logout_callback=None):
        super().__init__(parent)
        self.title("Customer Window - Product Catalogue")
        self.geometry("960x620")
        self.minsize(850, 500)
        self.customer = customer
        self.on_logout_callback = on_logout_callback
        self.cart = []  # [[prod_id, name, qty, price], ...]

        self.protocol("WM_DELETE_WINDOW", self.on_close)

        top_bar = ttk.Frame(self, padding=(20, 15))
        top_bar.pack(fill="x")

        welcome_text = f"Welcome, {customer.get('name', 'Customer')} ({customer.get('city', '')})"
        ttk.Label(top_bar, text=welcome_text, font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(side="left")

        self.btn_cart = ttk.Button(top_bar, text="My Cart (0)", style="Primary.TButton", command=self.open_cart)
        self.btn_cart.pack(side="right", padx=5)

        ttk.Button(top_bar, text="My Orders", command=self.open_orders).pack(side="right", padx=5)
        ttk.Button(top_bar, text="Logout", command=self.logout).pack(side="right", padx=5)

        # Filter & Search Frame
        filter_frame = ttk.LabelFrame(self, text="Filter & Search Products", padding=10)
        filter_frame.pack(fill="x", padx=20, pady=(0, 10))

        ttk.Label(filter_frame, text="Category:", font=FONT_HEAD).pack(side="left", padx=(5, 5))
        self.cat_cb = ttk.Combobox(filter_frame, state="readonly", width=16)
        self.cat_cb.pack(side="left", padx=5)
        self.cat_cb.bind("<<ComboboxSelected>>", lambda e: self.load_products())

        ttk.Label(filter_frame, text="Search:", font=FONT_HEAD).pack(side="left", padx=(15, 5))
        self.search_entry = ttk.Entry(filter_frame, width=22)
        self.search_entry.pack(side="left", padx=5)
        self.search_entry.bind("<Return>", lambda e: self.load_products())

        ttk.Button(filter_frame, text="Search", style="Secondary.TButton", command=self.load_products).pack(side="left", padx=5)

        ttk.Label(filter_frame, text="Sort:", font=FONT_HEAD).pack(side="left", padx=(15, 5))
        self.sort_cb = ttk.Combobox(filter_frame, values=["Price: Low to High", "Price: High to Low", "Name", "Rating"], state="readonly", width=18)
        self.sort_cb.set("Price: Low to High")
        self.sort_cb.pack(side="left", padx=5)
        self.sort_cb.bind("<<ComboboxSelected>>", lambda e: self.load_products())

        ttk.Button(filter_frame, text="Reset", command=self.reset_filters).pack(side="left", padx=10)

        # Product Table
        table_frame = ttk.Frame(self, padding=(20, 0))
        table_frame.pack(fill="both", expand=True)

        cols = ("prod_id", "prod_name", "category", "price", "stock_qty", "rating")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=12)

        self.tree.heading("prod_id", text="ID")
        self.tree.heading("prod_name", text="Product")
        self.tree.heading("category", text="Category")
        self.tree.heading("price", text="Price (Rs.)")
        self.tree.heading("stock_qty", text="In stock")
        self.tree.heading("rating", text="Rating")

        self.tree.column("prod_id", width=60, anchor="center")
        self.tree.column("prod_name", width=280, anchor="w")
        self.tree.column("category", width=130, anchor="center")
        self.tree.column("price", width=110, anchor="e")
        self.tree.column("stock_qty", width=110, anchor="center")
        self.tree.column("rating", width=90, anchor="center")

        tree_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")

        self.tree.tag_configure("out_of_stock", foreground="#9CA3AF")
        self.tree.tag_configure("low_stock", foreground="#D97706")

        # Bottom Bar: Quantity & Actions
        bottom_frame = ttk.Frame(self, padding=20)
        bottom_frame.pack(fill="x")

        ttk.Label(bottom_frame, text="Quantity:", font=FONT_HEAD).pack(side="left", padx=(0, 5))
        self.qty_spin = ttk.Spinbox(bottom_frame, from_=1, to=999, width=5)
        self.qty_spin.set(1)
        self.qty_spin.pack(side="left", padx=5)

        ttk.Button(bottom_frame, text="Add to Cart", style="Primary.TButton", command=self.add_to_cart).pack(side="left", padx=10)
        ttk.Button(bottom_frame, text="Write Review", command=self.write_review).pack(side="left", padx=10)
        ttk.Button(bottom_frame, text="View Reviews", command=self.view_reviews).pack(side="left", padx=5)

        self.populate_categories()
        self.load_products()

    def populate_categories(self):
        cats = catalogue.get_categories()
        cat_names = ["All"] + [c["cat_name"] for c in cats]
        self.cat_cb["values"] = cat_names
        self.cat_cb.set("All")

    def reset_filters(self):
        self.cat_cb.set("All")
        self.search_entry.delete(0, "end")
        self.sort_cb.set("Price: Low to High")
        self.load_products()

    def load_products(self):
        self.tree.delete(*self.tree.get_children())
        cat = self.cat_cb.get() or "All"
        kw = self.search_entry.get().strip()
        sort = self.sort_cb.get()

        products = catalogue.get_products(category=cat, search_text=kw, sort_by=sort)
        for p in products:
            rating_display = f"{p['avg_rating']:.1f} ★" if p["avg_rating"] is not None else "No ratings"
            stock_val = p["stock_qty"]
            stock_display = str(stock_val) if stock_val > 0 else "Out of stock"

            tags = ()
            if stock_val == 0:
                tags = ("out_of_stock",)
            elif stock_val < p.get("reorder_level", 10):
                tags = ("low_stock",)

            self.tree.insert("", "end", iid=str(p["prod_id"]), values=(
                p["prod_id"],
                p["prod_name"],
                p["cat_name"],
                f"{p['price']:.2f}",
                stock_display,
                rating_display
            ), tags=tags)

    def get_selected_product(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection", "Please select a product from the list.", parent=self)
            return None
        item = self.tree.item(selected[0])
        return item["values"]

    def add_to_cart(self):
        val = self.get_selected_product()
        if not val:
            return

        prod_id = int(val[0])
        name = val[1]
        price = Decimal(str(val[3]))
        stock_text = str(val[4])

        if stock_text == "Out of stock":
            messagebox.showerror("Out of Stock", f"Sorry, '{name}' is currently out of stock!", parent=self)
            return

        try:
            qty = int(self.qty_spin.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Quantity", "Please enter a valid positive integer quantity.", parent=self)
            return

        # Check if item is already in cart, update quantity
        found = False
        for item in self.cart:
            if item[0] == prod_id:
                item[2] += qty
                found = True
                break

        if not found:
            self.cart.append([prod_id, name, qty, price])

        total_count = sum(item[2] for item in self.cart)
        self.btn_cart.config(text=f"My Cart ({total_count})")
        messagebox.showinfo("Cart Updated", f"Added {qty} x '{name}' to cart!\nTotal items in cart: {total_count}", parent=self)

    def open_cart(self):
        CartCheckoutDialog(self, self.customer, self.cart, on_order_placed_callback=self.on_order_completed)

    def on_order_completed(self):
        total_count = sum(item[2] for item in self.cart)
        self.btn_cart.config(text=f"My Cart ({total_count})")
        self.load_products()

    def open_orders(self):
        CustomerOrdersWindow(self, self.customer, on_update_callback=self.load_products)

    def write_review(self):
        val = self.get_selected_product()
        if not val:
            return
        prod_id = int(val[0])
        prod_name = val[1]
        WriteReviewDialog(self, self.customer["cust_id"], prod_id, prod_name, on_review_submitted=self.load_products)

    def view_reviews(self):
        val = self.get_selected_product()
        if not val:
            return
        prod_id = int(val[0])
        prod_name = val[1]
        reviews = catalogue.get_product_reviews(prod_id)

        top = tk.Toplevel(self)
        top.title(f"Reviews for {prod_name}")
        top.geometry("520x400")
        top.transient(self)

        frame = ttk.Frame(top, padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=f"Customer Reviews: {prod_name}", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(anchor="w", pady=(0, 10))

        if not reviews:
            ttk.Label(frame, text="No reviews yet for this product.", font=FONT_REGULAR, foreground=COLOR_MUTED).pack(pady=20)
        else:
            text_box = tk.Text(frame, wrap="word", font=FONT_REGULAR, relief="solid", borderwidth=1)
            text_box.pack(fill="both", expand=True, pady=5)
            for r in reviews:
                stars = "★" * r["rating"] + "☆" * (5 - r["rating"])
                text_box.insert("end", f"{stars} ({r['rating']}/5) - by {r['customer_name']} on {r['review_date']}\n")
                text_box.insert("end", f"\"{r['comment']}\"\n\n" + "-"*50 + "\n\n")
            text_box.config(state="disabled")

        ttk.Button(frame, text="Close", command=top.destroy).pack(anchor="e", pady=5)

    def logout(self):
        self.destroy()
        if self.on_logout_callback:
            self.on_logout_callback()

    def on_close(self):
        self.logout()


# ---------------------------------------------------------------------
# WINDOW: ADMIN MANAGEMENT & REPORTS (Section 3.2.5, Fig 3.6, Fig 3.7)
# ---------------------------------------------------------------------
class AdminWindow(tk.Toplevel):
    def __init__(self, parent, admin_user, on_logout_callback=None):
        super().__init__(parent)
        self.title("Admin Window - Management & Reports")
        self.geometry("1020x680")
        self.minsize(900, 550)
        self.admin_user = admin_user
        self.on_logout_callback = on_logout_callback

        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Top Bar
        top_bar = ttk.Frame(self, padding=(20, 15))
        top_bar.pack(fill="x")

        ttk.Label(top_bar, text="Administrator Portal - Online Shopping System", font=FONT_TITLE, foreground=COLOR_PRIMARY).pack(side="left")
        ttk.Button(top_bar, text="Logout", command=self.logout).pack(side="right")

        # Tab Navigation Bar (Matches Fig 3.6 & 3.7)
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=(0, 15))

        self.tab_products = ttk.Frame(self.notebook, padding=15)
        self.tab_categories = ttk.Frame(self.notebook, padding=15)
        self.tab_orders = ttk.Frame(self.notebook, padding=15)
        self.tab_reports = ttk.Frame(self.notebook, padding=15)

        self.notebook.add(self.tab_products, text="  Products & Inventory  ")
        self.notebook.add(self.tab_categories, text="  Categories  ")
        self.notebook.add(self.tab_orders, text="  Orders  ")
        self.notebook.add(self.tab_reports, text="  Reports  ")

        self.setup_products_tab()
        self.setup_categories_tab()
        self.setup_orders_tab()
        self.setup_reports_tab()

    # -----------------------------------------------------------------
    # ADMIN TAB 1: PRODUCTS & INVENTORY (Fig 3.6)
    # -----------------------------------------------------------------
    def setup_products_tab(self):
        pane = ttk.PanedWindow(self.tab_products, orient="horizontal")
        pane.pack(fill="both", expand=True)

        # Left: Product List
        left_frame = ttk.Frame(pane, padding=(0, 0, 15, 0))
        pane.add(left_frame, weight=3)

        ttk.Label(left_frame, text="Product Catalogue & Stock", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(anchor="w", pady=(0, 5))

        cols = ("prod_id", "prod_name", "category", "price", "stock_qty", "reorder_level")
        self.prod_tree = ttk.Treeview(left_frame, columns=cols, show="headings", height=14)
        self.prod_tree.heading("prod_id", text="ID")
        self.prod_tree.heading("prod_name", text="Product")
        self.prod_tree.heading("category", text="Category")
        self.prod_tree.heading("price", text="Price")
        self.prod_tree.heading("stock_qty", text="Stock")
        self.prod_tree.heading("reorder_level", text="Reorder")

        self.prod_tree.column("prod_id", width=50, anchor="center")
        self.prod_tree.column("prod_name", width=180, anchor="w")
        self.prod_tree.column("category", width=100, anchor="center")
        self.prod_tree.column("price", width=80, anchor="e")
        self.prod_tree.column("stock_qty", width=70, anchor="center")
        self.prod_tree.column("reorder_level", width=70, anchor="center")

        tree_scroll = ttk.Scrollbar(left_frame, orient="vertical", command=self.prod_tree.yview)
        self.prod_tree.configure(yscrollcommand=tree_scroll.set)
        self.prod_tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")

        self.prod_tree.tag_configure("low_stock", foreground="#DC2626", background="#FEF2F2")
        self.prod_tree.bind("<<TreeviewSelect>>", self.on_prod_select)

        # Right: Product Details Form
        right_frame = ttk.LabelFrame(pane, text="Product Details", padding=15)
        pane.add(right_frame, weight=2)

        ttk.Label(right_frame, text="Name:", font=FONT_HEAD).grid(row=0, column=0, sticky="w", pady=6)
        self.p_name_entry = ttk.Entry(right_frame, width=24)
        self.p_name_entry.grid(row=0, column=1, sticky="ew", pady=6)

        ttk.Label(right_frame, text="Category:", font=FONT_HEAD).grid(row=1, column=0, sticky="w", pady=6)
        self.p_cat_cb = ttk.Combobox(right_frame, state="readonly", width=22)
        self.p_cat_cb.grid(row=1, column=1, sticky="ew", pady=6)

        ttk.Label(right_frame, text="Price (Rs.):", font=FONT_HEAD).grid(row=2, column=0, sticky="w", pady=6)
        self.p_price_entry = ttk.Entry(right_frame, width=24)
        self.p_price_entry.grid(row=2, column=1, sticky="ew", pady=6)

        ttk.Label(right_frame, text="Stock:", font=FONT_HEAD).grid(row=3, column=0, sticky="w", pady=6)
        self.p_stock_entry = ttk.Entry(right_frame, width=24)
        self.p_stock_entry.grid(row=3, column=1, sticky="ew", pady=6)

        ttk.Label(right_frame, text="Reorder:", font=FONT_HEAD).grid(row=4, column=0, sticky="w", pady=6)
        self.p_reorder_entry = ttk.Entry(right_frame, width=24)
        self.p_reorder_entry.grid(row=4, column=1, sticky="ew", pady=6)

        btn_grid = ttk.Frame(right_frame)
        btn_grid.grid(row=5, column=0, columnspan=2, pady=15, sticky="ew")

        ttk.Button(btn_grid, text="Add", style="Primary.TButton", command=self.add_product_action).grid(row=0, column=0, padx=3, pady=3)
        ttk.Button(btn_grid, text="Update", command=self.update_product_action).grid(row=0, column=1, padx=3, pady=3)
        ttk.Button(btn_grid, text="Delete", style="Danger.TButton", command=self.delete_product_action).grid(row=1, column=0, padx=3, pady=3)
        ttk.Button(btn_grid, text="Update Stock", style="Secondary.TButton", command=self.update_stock_action).grid(row=1, column=1, padx=3, pady=3)

        ttk.Label(right_frame, text="Low-stock items (stock < reorder level) are highlighted in red for restocking.",
                  font=FONT_SMALL, foreground=COLOR_MUTED, wraplength=200).grid(row=6, column=0, columnspan=2, pady=10)

        self.selected_prod_id = None
        self.categories_map = {}  # cat_name -> cat_id
        self.load_admin_products()

    def load_admin_products(self):
        self.prod_tree.delete(*self.prod_tree.get_children())
        cats = catalogue.get_categories()
        self.categories_map = {c["cat_name"]: c["cat_id"] for c in cats}
        self.p_cat_cb["values"] = list(self.categories_map.keys())

        products = admin.get_all_products_admin()
        for p in products:
            tags = ()
            if p["stock_qty"] < p["reorder_level"]:
                tags = ("low_stock",)

            self.prod_tree.insert("", "end", iid=str(p["prod_id"]), values=(
                p["prod_id"],
                p["prod_name"],
                p["cat_name"],
                f"{p['price']:.2f}",
                p["stock_qty"],
                p["reorder_level"]
            ), tags=tags)

    def on_prod_select(self, event):
        selected = self.prod_tree.selection()
        if not selected:
            return
        vals = self.prod_tree.item(selected[0])["values"]
        self.selected_prod_id = int(vals[0])

        self.p_name_entry.delete(0, "end")
        self.p_name_entry.insert(0, vals[1])

        self.p_cat_cb.set(vals[2])

        self.p_price_entry.delete(0, "end")
        self.p_price_entry.insert(0, str(vals[3]))

        self.p_stock_entry.delete(0, "end")
        self.p_stock_entry.insert(0, str(vals[4]))

        self.p_reorder_entry.delete(0, "end")
        self.p_reorder_entry.insert(0, str(vals[5]))

    def add_product_action(self):
        name = self.p_name_entry.get().strip()
        cat_name = self.p_cat_cb.get()
        cat_id = self.categories_map.get(cat_name)
        price = self.p_price_entry.get().strip()
        stock = self.p_stock_entry.get().strip()
        reorder = self.p_reorder_entry.get().strip()

        if not (name and cat_id and price and stock and reorder):
            messagebox.showwarning("Validation", "Please fill in all product fields.", parent=self)
            return

        ok, msg = admin.add_product(name, cat_id, price, stock, reorder)
        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            self.load_admin_products()
        else:
            messagebox.showerror("Error", msg, parent=self)

    def update_product_action(self):
        if not self.selected_prod_id:
            messagebox.showwarning("Selection", "Please select a product from the table first.", parent=self)
            return

        name = self.p_name_entry.get().strip()
        cat_name = self.p_cat_cb.get()
        cat_id = self.categories_map.get(cat_name)
        price = self.p_price_entry.get().strip()
        stock = self.p_stock_entry.get().strip()
        reorder = self.p_reorder_entry.get().strip()

        ok, msg = admin.update_product(self.selected_prod_id, name, cat_id, price, stock, reorder)
        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            self.load_admin_products()
        else:
            messagebox.showerror("Error", msg, parent=self)

    def update_stock_action(self):
        if not self.selected_prod_id:
            messagebox.showwarning("Selection", "Please select a product to update stock.", parent=self)
            return

        stock = self.p_stock_entry.get().strip()
        ok, msg = admin.update_product_stock(self.selected_prod_id, stock)
        if ok:
            messagebox.showinfo("Stock Updated", f"{msg}\n\nNote: 'trg_stock_audit' has recorded this change in the stock_audit table.", parent=self)
            self.load_admin_products()
        else:
            messagebox.showerror("Error", msg, parent=self)

    def delete_product_action(self):
        if not self.selected_prod_id:
            messagebox.showwarning("Selection", "Please select a product to delete.", parent=self)
            return

        if not messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete Product #{self.selected_prod_id}?", parent=self):
            return

        ok, msg = admin.delete_product(self.selected_prod_id)
        if ok:
            messagebox.showinfo("Deleted", msg, parent=self)
            self.selected_prod_id = None
            self.load_admin_products()
        else:
            messagebox.showerror("Delete Protected", msg, parent=self)

    # -----------------------------------------------------------------
    # ADMIN TAB 2: CATEGORIES
    # -----------------------------------------------------------------
    def setup_categories_tab(self):
        pane = ttk.PanedWindow(self.tab_categories, orient="horizontal")
        pane.pack(fill="both", expand=True)

        left_frame = ttk.Frame(pane, padding=(0, 0, 15, 0))
        pane.add(left_frame, weight=3)

        ttk.Label(left_frame, text="Product Categories", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(anchor="w", pady=(0, 5))

        cols = ("cat_id", "cat_name", "description")
        self.cat_tree = ttk.Treeview(left_frame, columns=cols, show="headings", height=14)
        self.cat_tree.heading("cat_id", text="ID")
        self.cat_tree.heading("cat_name", text="Category Name")
        self.cat_tree.heading("description", text="Description")

        self.cat_tree.column("cat_id", width=60, anchor="center")
        self.cat_tree.column("cat_name", width=180, anchor="w")
        self.cat_tree.column("description", width=300, anchor="w")
        self.cat_tree.pack(fill="both", expand=True)

        self.cat_tree.bind("<<TreeviewSelect>>", self.on_cat_select)

        # Right: Category Form
        right_frame = ttk.LabelFrame(pane, text="Category Details", padding=15)
        pane.add(right_frame, weight=2)

        ttk.Label(right_frame, text="Category Name:", font=FONT_HEAD).pack(anchor="w", pady=(0, 3))
        self.c_name_entry = ttk.Entry(right_frame, width=28)
        self.c_name_entry.pack(fill="x", pady=(0, 10))

        ttk.Label(right_frame, text="Description:", font=FONT_HEAD).pack(anchor="w", pady=(0, 3))
        self.c_desc_entry = ttk.Entry(right_frame, width=28)
        self.c_desc_entry.pack(fill="x", pady=(0, 15))

        btn_row = ttk.Frame(right_frame)
        btn_row.pack(fill="x")
        ttk.Button(btn_row, text="Add", style="Primary.TButton", command=self.add_category_action).pack(side="left", padx=3)
        ttk.Button(btn_row, text="Update", command=self.update_category_action).pack(side="left", padx=3)
        ttk.Button(btn_row, text="Delete", style="Danger.TButton", command=self.delete_category_action).pack(side="left", padx=3)

        self.selected_cat_id = None
        self.load_admin_categories()

    def load_admin_categories(self):
        self.cat_tree.delete(*self.cat_tree.get_children())
        cats = catalogue.get_categories()
        for c in cats:
            self.cat_tree.insert("", "end", iid=str(c["cat_id"]), values=(
                c["cat_id"],
                c["cat_name"],
                c.get("description", "")
            ))

    def on_cat_select(self, event):
        selected = self.cat_tree.selection()
        if not selected:
            return
        vals = self.cat_tree.item(selected[0])["values"]
        self.selected_cat_id = int(vals[0])
        self.c_name_entry.delete(0, "end")
        self.c_name_entry.insert(0, vals[1])
        self.c_desc_entry.delete(0, "end")
        self.c_desc_entry.insert(0, str(vals[2]))

    def add_category_action(self):
        name = self.c_name_entry.get().strip()
        desc = self.c_desc_entry.get().strip()
        ok, msg = admin.add_category(name, desc)
        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            self.load_admin_categories()
            self.load_admin_products()
        else:
            messagebox.showerror("Error", msg, parent=self)

    def update_category_action(self):
        if not self.selected_cat_id:
            messagebox.showwarning("Selection", "Select a category first.", parent=self)
            return
        name = self.c_name_entry.get().strip()
        desc = self.c_desc_entry.get().strip()
        ok, msg = admin.update_category(self.selected_cat_id, name, desc)
        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            self.load_admin_categories()
            self.load_admin_products()
        else:
            messagebox.showerror("Error", msg, parent=self)

    def delete_category_action(self):
        if not self.selected_cat_id:
            messagebox.showwarning("Selection", "Select a category to delete.", parent=self)
            return
        if not messagebox.askyesno("Confirm Delete", f"Delete category #{self.selected_cat_id}?", parent=self):
            return
        ok, msg = admin.delete_category(self.selected_cat_id)
        if ok:
            messagebox.showinfo("Deleted", msg, parent=self)
            self.selected_cat_id = None
            self.load_admin_categories()
            self.load_admin_products()
        else:
            messagebox.showerror("Protected by Foreign Key", msg, parent=self)

    # -----------------------------------------------------------------
    # ADMIN TAB 3: ORDERS MANAGEMENT
    # -----------------------------------------------------------------
    def setup_orders_tab(self):
        top_ctrl = ttk.Frame(self.tab_orders)
        top_ctrl.pack(fill="x", pady=(0, 10))

        ttk.Label(top_ctrl, text="Customer Orders & Fulfillment", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(side="left")
        ttk.Button(top_ctrl, text="Refresh Orders", command=self.load_admin_orders).pack(side="right")

        cols = ("order_id", "customer", "email", "date", "status", "total", "pay_method", "pay_status")
        self.order_tree = ttk.Treeview(self.tab_orders, columns=cols, show="headings", height=12)

        self.order_tree.heading("order_id", text="Order ID")
        self.order_tree.heading("customer", text="Customer Name")
        self.order_tree.heading("email", text="Email")
        self.order_tree.heading("date", text="Date")
        self.order_tree.heading("status", text="Order Status")
        self.order_tree.heading("total", text="Total (Rs.)")
        self.order_tree.heading("pay_method", text="Payment")
        self.order_tree.heading("pay_status", text="Pay Status")

        self.order_tree.column("order_id", width=70, anchor="center")
        self.order_tree.column("customer", width=140, anchor="w")
        self.order_tree.column("email", width=160, anchor="w")
        self.order_tree.column("date", width=130, anchor="center")
        self.order_tree.column("status", width=90, anchor="center")
        self.order_tree.column("total", width=90, anchor="e")
        self.order_tree.column("pay_method", width=80, anchor="center")
        self.order_tree.column("pay_status", width=80, anchor="center")

        self.order_tree.pack(fill="both", expand=True)

        self.order_tree.tag_configure("Placed", foreground="#1D4ED8")
        self.order_tree.tag_configure("Shipped", foreground="#D97706")
        self.order_tree.tag_configure("Delivered", foreground="#15803D")
        self.order_tree.tag_configure("Cancelled", foreground="#DC2626")

        ctrl_frame = ttk.LabelFrame(self.tab_orders, text="Order Actions", padding=10)
        ctrl_frame.pack(fill="x", pady=10)

        ttk.Button(ctrl_frame, text="View Line Items", command=self.admin_view_items).pack(side="left", padx=5)

        ttk.Label(ctrl_frame, text="Change Status:", font=FONT_HEAD).pack(side="left", padx=(20, 5))
        self.status_cb = ttk.Combobox(ctrl_frame, values=["Placed", "Shipped", "Delivered", "Cancelled"], state="readonly", width=14)
        self.status_cb.set("Shipped")
        self.status_cb.pack(side="left", padx=5)

        ttk.Button(ctrl_frame, text="Update Status", style="Primary.TButton", command=self.admin_update_status).pack(side="left", padx=10)

        self.load_admin_orders()

    def load_admin_orders(self):
        self.order_tree.delete(*self.order_tree.get_children())
        rows = admin.get_all_orders_admin()
        for r in rows:
            st = r["status"]
            self.order_tree.insert("", "end", iid=str(r["order_id"]), values=(
                r["order_id"],
                r["customer_name"],
                r["customer_email"],
                r["date_formatted"],
                st,
                f"{r['total_amount']:.2f}",
                r["payment_method"] or "N/A",
                r["pay_status"] or "Pending"
            ), tags=(st,))

    def admin_view_items(self):
        selected = self.order_tree.selection()
        if not selected:
            messagebox.showwarning("Selection", "Please select an order first.", parent=self)
            return
        order_id = int(selected[0])
        OrderItemsDialog(self, order_id)

    def admin_update_status(self):
        selected = self.order_tree.selection()
        if not selected:
            messagebox.showwarning("Selection", "Please select an order to update.", parent=self)
            return
        order_id = int(selected[0])
        new_status = self.status_cb.get()

        ok, msg = admin.update_order_status(order_id, new_status)
        if ok:
            messagebox.showinfo("Status Updated", msg, parent=self)
            self.load_admin_orders()
            self.load_admin_products()
        else:
            messagebox.showerror("Error", msg, parent=self)

    # -----------------------------------------------------------------
    # ADMIN TAB 4: REPORTS (Fig 3.7 & Section 5.5)
    # -----------------------------------------------------------------
    def setup_reports_tab(self):
        # 4 Report Buttons as per Fig 3.7
        btn_bar = ttk.Frame(self.tab_reports, padding=(0, 0, 0, 10))
        btn_bar.pack(fill="x")

        ttk.Button(btn_bar, text="Low Stock", style="Secondary.TButton", command=self.show_low_stock_report).pack(side="left", padx=5)
        ttk.Button(btn_bar, text="Sales by Category", style="Secondary.TButton", command=self.show_sales_by_category_report).pack(side="left", padx=5)
        ttk.Button(btn_bar, text="Top Selling", style="Secondary.TButton", command=self.show_top_selling_report).pack(side="left", padx=5)
        ttk.Button(btn_bar, text="Stock Audit", style="Secondary.TButton", command=self.show_stock_audit_report).pack(side="left", padx=5)

        self.report_title_lbl = ttk.Label(self.tab_reports, text="Admin Report View", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY)
        self.report_title_lbl.pack(anchor="w", pady=(10, 5))

        self.report_table_frame = ttk.Frame(self.tab_reports)
        self.report_table_frame.pack(fill="both", expand=True)

        self.report_tree = None

        self.report_note_lbl = ttk.Label(self.tab_reports, text="", font=FONT_SMALL, foreground=COLOR_MUTED)
        self.report_note_lbl.pack(anchor="w", pady=(5, 0))

        # Show low stock report by default
        self.show_low_stock_report()

    def reset_report_tree(self, columns, headings, widths, alignments=None):
        if self.report_tree:
            self.report_tree.destroy()

        self.report_tree = ttk.Treeview(self.report_table_frame, columns=columns, show="headings", height=12)
        for idx, col in enumerate(columns):
            self.report_tree.heading(col, text=headings[idx])
            align = alignments[idx] if alignments else "center"
            self.report_tree.column(col, width=widths[idx], anchor=align)

        scroll = ttk.Scrollbar(self.report_table_frame, orient="vertical", command=self.report_tree.yview)
        self.report_tree.configure(yscrollcommand=scroll.set)
        self.report_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def show_low_stock_report(self):
        self.report_title_lbl.config(text="Report: Low-Stock Products (stock_qty < reorder_level)")
        self.report_note_lbl.config(text="Query: SELECT prod_id, prod_name, stock_qty, reorder_level FROM product WHERE stock_qty < reorder_level;")

        self.reset_report_tree(
            columns=("prod_id", "prod_name", "cat_name", "stock_qty", "reorder_level"),
            headings=("Product ID", "Product Name", "Category", "Current Stock", "Reorder Level"),
            widths=(80, 240, 140, 100, 100),
            alignments=("center", "w", "center", "center", "center")
        )

        rows = admin.get_low_stock_report()
        for r in rows:
            self.report_tree.insert("", "end", values=(
                r["prod_id"], r["prod_name"], r["cat_name"], r["stock_qty"], r["reorder_level"]
            ))

    def show_sales_by_category_report(self):
        self.report_title_lbl.config(text="Report: Sales by Category (Cancelled Orders Excluded)")
        self.report_note_lbl.config(text="Query: SELECT c.cat_name, SUM(oi.quantity * oi.unit_price) AS sales FROM order_item oi JOIN orders o ... GROUP BY c.cat_name;")

        self.reset_report_tree(
            columns=("cat_name", "units_sold", "sales"),
            headings=("Category Name", "Total Units Sold", "Total Revenue (Rs.)"),
            widths=(220, 140, 160),
            alignments=("w", "center", "e")
        )

        rows = admin.get_sales_by_category_report()
        for r in rows:
            self.report_tree.insert("", "end", values=(
                r["cat_name"], r["units_sold"], f"{r['sales']:.2f}"
            ))

    def show_top_selling_report(self):
        self.report_title_lbl.config(text="Report: Top 5 Best-Selling Products")
        self.report_note_lbl.config(text="Query: SELECT p.prod_name, SUM(oi.quantity) AS units_sold FROM order_item oi JOIN product p ... LIMIT 5;")

        self.reset_report_tree(
            columns=("prod_id", "prod_name", "cat_name", "units_sold", "revenue"),
            headings=("Product ID", "Product Name", "Category", "Units Sold", "Total Revenue (Rs.)"),
            widths=(80, 240, 140, 110, 130),
            alignments=("center", "w", "center", "center", "e")
        )

        rows = admin.get_top_selling_report()
        for r in rows:
            self.report_tree.insert("", "end", values=(
                r["prod_id"], r["prod_name"], r["cat_name"], r["units_sold"], f"{r['revenue']:.2f}"
            ))

    def show_stock_audit_report(self):
        self.report_title_lbl.config(text="Report: STOCK_AUDIT History (Logged by trg_stock_audit Trigger)")
        self.report_note_lbl.config(text="STOCK_AUDIT rows are written automatically by trg_stock_audit on product updates.")

        self.reset_report_tree(
            columns=("log_id", "prod_name", "old_qty", "new_qty", "changed_on", "reason"),
            headings=("Log ID", "Product", "Old Qty", "New Qty", "Changed On", "Reason"),
            widths=(70, 200, 80, 80, 160, 160),
            alignments=("center", "w", "center", "center", "center", "w")
        )

        rows = admin.get_stock_audit_report()
        for r in rows:
            self.report_tree.insert("", "end", values=(
                r["log_id"], r["prod_name"], r["old_qty"], r["new_qty"], r["changed_on"], r["reason"]
            ))

    def logout(self):
        self.destroy()
        if self.on_logout_callback:
            self.on_logout_callback()

    def on_close(self):
        self.logout()


# ---------------------------------------------------------------------
# MAIN LOGIN & REGISTRATION WINDOW (Section 3.2.1, Fig 3.2)
# ---------------------------------------------------------------------
class ShoppingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Online Shopping Management System - Login / Registration")
        self.geometry("880x560")
        self.minsize(820, 520)
        apply_global_styles(self)

        self.active_child = None

        # Main Header
        header = ttk.Frame(self, padding=(20, 15))
        header.pack(fill="x")

        ttk.Label(header, text="Online Shopping Management System", font=FONT_TITLE, foreground=COLOR_PRIMARY).pack(anchor="center")
        ttk.Label(header, text="Bangalore Institute of Technology • Dept. of CS&E / ECE • VTU", font=FONT_SMALL, foreground=COLOR_MUTED).pack(anchor="center")

        # Two-panel layout container (Matches Fig 3.2)
        container = ttk.Frame(self, padding=20)
        container.pack(fill="both", expand=True)

        pane = ttk.PanedWindow(container, orient="horizontal")
        pane.pack(fill="both", expand=True)

        # -------------------------------------------------------------
        # LEFT PANEL: LOGIN
        # -------------------------------------------------------------
        left_card = ttk.LabelFrame(pane, text="  LOGIN  ", padding=20)
        pane.add(left_card, weight=1)

        ttk.Label(left_card, text="Existing User Login", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(anchor="w", pady=(0, 15))

        ttk.Label(left_card, text="E-mail:", font=FONT_HEAD).pack(anchor="w", pady=(5, 2))
        self.login_email = ttk.Entry(left_card, width=32)
        self.login_email.pack(fill="x", pady=(0, 10))
        self.login_email.insert(0, "aditi@example.com")

        ttk.Label(left_card, text="Password:", font=FONT_HEAD).pack(anchor="w", pady=(5, 2))
        self.login_pwd = ttk.Entry(left_card, width=32, show="*")
        self.login_pwd.pack(fill="x", pady=(0, 20))
        self.login_pwd.insert(0, "password123")
        self.login_pwd.bind("<Return>", lambda e: self.do_login())

        login_btn_row = ttk.Frame(left_card)
        login_btn_row.pack(fill="x", pady=5)

        ttk.Button(login_btn_row, text="Login", style="Primary.TButton", command=self.do_login).pack(side="left", padx=(0, 10))

        # Quick Demo Fill Buttons
        demo_frame = ttk.LabelFrame(left_card, text="Quick Demo Credentials", padding=10)
        demo_frame.pack(fill="x", pady=20)

        demo_btns = ttk.Frame(demo_frame)
        demo_btns.pack(fill="x")
        ttk.Button(demo_btns, text="Customer (Aditi)", command=self.fill_customer_demo).pack(side="left", padx=2)
        ttk.Button(demo_btns, text="Admin", style="Secondary.TButton", command=self.fill_admin_demo).pack(side="left", padx=2)

        # -------------------------------------------------------------
        # RIGHT PANEL: REGISTRATION
        # -------------------------------------------------------------
        right_card = ttk.LabelFrame(pane, text="  NEW CUSTOMER REGISTRATION  ", padding=20)
        pane.add(right_card, weight=1)

        ttk.Label(right_card, text="Create New Account", font=FONT_SUBTITLE, foreground=COLOR_PRIMARY).pack(anchor="w", pady=(0, 10))

        form = ttk.Frame(right_card)
        form.pack(fill="x")

        labels = ["Name", "E-mail", "Phone", "City", "Address", "Password"]
        self.reg_entries = {}

        for idx, lbl in enumerate(labels):
            ttk.Label(form, text=f"{lbl}:", font=FONT_HEAD).grid(row=idx, column=0, sticky="w", pady=4, padx=(0, 10))
            show_char = "*" if lbl == "Password" else ""
            ent = ttk.Entry(form, width=28, show=show_char)
            ent.grid(row=idx, column=1, sticky="ew", pady=4)
            self.reg_entries[lbl.lower()] = ent

        reg_btn_row = ttk.Frame(right_card)
        reg_btn_row.pack(fill="x", pady=15)

        ttk.Button(reg_btn_row, text="Create Account", style="Success.TButton", command=self.do_register).pack(side="left", padx=(0, 10))
        ttk.Button(reg_btn_row, text="Clear", command=self.clear_registration).pack(side="left")

        # Bottom status and settings bar
        footer = ttk.Frame(self, padding=(20, 8))
        footer.pack(fill="x", side="bottom")

        self.db_status_lbl = ttk.Label(footer, text="Database: Checking...", font=FONT_SMALL, foreground=COLOR_MUTED)
        self.db_status_lbl.pack(side="left")

        ttk.Button(footer, text="Database Settings", command=self.open_db_settings).pack(side="right")

        self.check_database_on_start()

    def fill_customer_demo(self):
        self.login_email.delete(0, "end")
        self.login_email.insert(0, "aditi@example.com")
        self.login_pwd.delete(0, "end")
        self.login_pwd.insert(0, "password123")

    def fill_admin_demo(self):
        self.login_email.delete(0, "end")
        self.login_email.insert(0, "admin@shop.com")
        self.login_pwd.delete(0, "end")
        self.login_pwd.insert(0, "admin123")

    def clear_registration(self):
        for ent in self.reg_entries.values():
            ent.delete(0, "end")

    def check_database_on_start(self):
        ok, msg = test_connection()
        if ok:
            self.db_status_lbl.config(text="MySQL Database: Connected (online_shop)", foreground=COLOR_SUCCESS)
        else:
            self.db_status_lbl.config(text="MySQL Database: Disconnected (Click 'Database Settings')", foreground=COLOR_DANGER)

    def open_db_settings(self):
        DBConfigDialog(self, on_success_callback=self.check_database_on_start)

    def do_login(self):
        email = self.login_email.get().strip()
        pwd = self.login_pwd.get()

        ok, user_or_err, is_admin = auth.login(email, pwd)
        if not ok:
            messagebox.showerror("Login Failed", str(user_or_err), parent=self)
            return

        self.withdraw()  # Hide login window

        if is_admin:
            self.active_child = AdminWindow(self, user_or_err, on_logout_callback=self.on_child_closed)
        else:
            self.active_child = CustomerWindow(self, user_or_err, on_logout_callback=self.on_child_closed)

    def do_register(self):
        name = self.reg_entries["name"].get().strip()
        email = self.reg_entries["e-mail"].get().strip()
        phone = self.reg_entries["phone"].get().strip()
        city = self.reg_entries["city"].get().strip()
        address = self.reg_entries["address"].get().strip()
        pwd = self.reg_entries["password"].get()

        ok, msg = auth.register(name, email, phone, address, city, pwd)
        if ok:
            messagebox.showinfo("Registration Succeeded", f"{msg}\n\nYou can now log in with your credentials.", parent=self)
            self.clear_registration()
            self.login_email.delete(0, "end")
            self.login_email.insert(0, email)
            self.login_pwd.delete(0, "end")
            self.login_pwd.insert(0, pwd)
        else:
            messagebox.showerror("Registration Error", msg, parent=self)

    def on_child_closed(self):
        self.active_child = None
        self.deiconify()  # Show login window again
        self.check_database_on_start()


# ---------------------------------------------------------------------
# APPLICATION ENTRY POINT
# ---------------------------------------------------------------------
def main():
    app = ShoppingApp()
    app.mainloop()

if __name__ == "__main__":
    main()
