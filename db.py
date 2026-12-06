"""
db.py - Database access layer.

Every SQL statement the application runs lives in this file. The GUI
(app.py) never talks to MySQL directly; it calls the functions below.
Separating them this way means the interface code stays readable and the
database code can be tested on its own.
"""

import mysql.connector
from mysql.connector import Error

# ---------------------------------------------------------------------
# Connection settings
# ---------------------------------------------------------------------
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "shop_inventory",
}


def get_connection():
    """Open a new connection to the MySQL server."""
    return mysql.connector.connect(**DB_CONFIG)


def test_connection():
    """Return (True, version) if MySQL can be reached, else (False, error)."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT VERSION()")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        return True, version
    except Error as e:
        return False, str(e)


def run_query(sql, params=()):
    """Run a SELECT and return all rows as a list of dictionaries."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def run_command(sql, params=()):
    """Run an INSERT / UPDATE / DELETE and return rows affected."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params)
    conn.commit()
    affected = cur.rowcount
    cur.close()
    conn.close()
    return affected


# =====================================================================
# SUPPLIER - CRUD
# =====================================================================

def get_suppliers():
    return run_query("SELECT * FROM supplier ORDER BY name")


def add_supplier(name, phone, email, address):
    return run_command(
        "INSERT INTO supplier (name, phone, email, address) VALUES (%s, %s, %s, %s)",
        (name, phone, email, address),
    )


def update_supplier(supplier_id, name, phone, email, address):
    return run_command(
        "UPDATE supplier SET name=%s, phone=%s, email=%s, address=%s WHERE supplier_id=%s",
        (name, phone, email, address, supplier_id),
    )


def delete_supplier(supplier_id):
    return run_command("DELETE FROM supplier WHERE supplier_id=%s", (supplier_id,))


# =====================================================================
# PRODUCT - CRUD
# =====================================================================

PRODUCT_SELECT = """
    SELECT p.product_id, p.name, p.category, p.price, p.quantity,
           p.reorder_level, p.supplier_id, s.name AS supplier_name
    FROM product p
    LEFT JOIN supplier s ON p.supplier_id = s.supplier_id
"""


def get_products(search="", category=""):
    """Read products, optionally filtered by a search word and/or category."""
    sql = PRODUCT_SELECT + " WHERE 1=1"
    params = []
    if search:
        sql += " AND p.name LIKE %s"
        params.append(f"%{search}%")
    if category:
        sql += " AND p.category = %s"
        params.append(category)
    sql += " ORDER BY p.product_id"
    return run_query(sql, tuple(params))


def get_product(product_id):
    rows = run_query(PRODUCT_SELECT + " WHERE p.product_id = %s", (product_id,))
    return rows[0] if rows else None


def add_product(name, category, price, quantity, reorder_level, supplier_id):
    return run_command(
        """INSERT INTO product (name, category, price, quantity, reorder_level, supplier_id)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (name, category, price, quantity, reorder_level, supplier_id),
    )


def update_product(product_id, name, category, price, quantity, reorder_level, supplier_id):
    return run_command(
        """UPDATE product
           SET name=%s, category=%s, price=%s, quantity=%s,
               reorder_level=%s, supplier_id=%s
           WHERE product_id=%s""",
        (name, category, price, quantity, reorder_level, supplier_id, product_id),
    )


def delete_product(product_id):
    return run_command("DELETE FROM product WHERE product_id=%s", (product_id,))


def get_categories():
    rows = run_query("SELECT DISTINCT category FROM product ORDER BY category")
    return [r["category"] for r in rows]


# =====================================================================
# STOCK MOVEMENT
# =====================================================================

def record_movement(product_id, movement_type, quantity, note=""):
    """
    Record a stock-in or stock-out and adjust the product quantity.

    Both statements run inside ONE transaction: either the movement row
    and the new quantity are both saved, or neither is. This prevents the
    stock count from drifting away from the movement history.
    """
    conn = get_connection()
    try:
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)

        cur.execute("SELECT quantity FROM product WHERE product_id=%s FOR UPDATE",
                    (product_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError("Product not found.")

        current = row["quantity"]
        if movement_type == "IN":
            new_qty = current + quantity
        else:
            if quantity > current:
                raise ValueError(
                    f"Cannot remove {quantity} units - only {current} in stock."
                )
            new_qty = current - quantity

        cur.execute("UPDATE product SET quantity=%s WHERE product_id=%s",
                    (new_qty, product_id))
        cur.execute(
            """INSERT INTO stock_movement (product_id, movement_type, quantity, note)
               VALUES (%s, %s, %s, %s)""",
            (product_id, movement_type, quantity, note),
        )
        conn.commit()
        cur.close()
        return new_qty
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_movements(limit=200):
    return run_query(
        """SELECT m.movement_id, p.name AS product_name, m.movement_type,
                  m.quantity, m.movement_date, m.note
           FROM stock_movement m
           JOIN product p ON m.product_id = p.product_id
           ORDER BY m.movement_date DESC, m.movement_id DESC
           LIMIT %s""",
        (limit,),
    )


# =====================================================================
# LOW STOCK ALERT  (the main business function)
# =====================================================================

def get_low_stock():
    """Products at or below their reorder level, most urgent first."""
    return run_query(
        """SELECT p.product_id, p.name, p.category, p.quantity, p.reorder_level,
                  (p.reorder_level - p.quantity) AS shortage,
                  s.name AS supplier_name, s.phone AS supplier_phone
           FROM product p
           LEFT JOIN supplier s ON p.supplier_id = s.supplier_id
           WHERE p.quantity <= p.reorder_level
           ORDER BY shortage DESC, p.name"""
    )


# =====================================================================
# REPORTS
# =====================================================================

def report_stock_value_by_category():
    return run_query(
        """SELECT category,
                  COUNT(*)                  AS product_count,
                  SUM(quantity)             AS total_units,
                  SUM(price * quantity)     AS stock_value
           FROM product
           GROUP BY category
           ORDER BY stock_value DESC"""
    )


def report_movement_summary():
    return run_query(
        """SELECT p.name AS product_name,
                  SUM(CASE WHEN m.movement_type='IN'  THEN m.quantity ELSE 0 END) AS total_in,
                  SUM(CASE WHEN m.movement_type='OUT' THEN m.quantity ELSE 0 END) AS total_out,
                  p.quantity AS current_stock
           FROM product p
           JOIN stock_movement m ON p.product_id = m.product_id
           GROUP BY p.product_id, p.name, p.quantity
           ORDER BY total_out DESC"""
    )


def report_summary_numbers():
    rows = run_query(
        """SELECT COUNT(*)                                AS total_products,
                  COALESCE(SUM(quantity), 0)              AS total_units,
                  COALESCE(SUM(price * quantity), 0)      AS total_value,
                  SUM(quantity <= reorder_level)          AS low_stock_count
           FROM product"""
    )
    return rows[0]
