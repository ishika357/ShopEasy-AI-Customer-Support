
import sqlite3
from datetime import datetime

DB_NAME = "shopeasy.db"


# ==========================================
# 1. DATABASE CONNECTION
# ==========================================

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def get_columns(cursor, table_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    return [row["name"] for row in cursor.fetchall()]


def add_column_if_missing(cursor, table, column, definition):
    columns = get_columns(cursor, table)

    if column not in columns:
        cursor.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )


# ==========================================
# 2. DATABASE SETUP AND MIGRATION
# ==========================================

def setup_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            customer_name TEXT,
            product_name TEXT,
            amount REAL,
            status TEXT DEFAULT 'Processing',
            delivery_date TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS return_requests (
            return_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT,
            reason TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cancellations (
            cancellation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT,
            reason TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS support_tickets (
            ticket_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            email TEXT,
            subject TEXT,
            description TEXT,
            status TEXT DEFAULT 'Open',
            created_at TEXT
        )
    """)

    # Migrate older order database schemas safely.
    add_column_if_missing(
        cursor, "orders", "order_status", "TEXT"
    )
    add_column_if_missing(
        cursor, "orders", "actual_delivery_date", "TEXT"
    )

    order_columns = get_columns(cursor, "orders")

    if "status" in order_columns:
        cursor.execute("""
            UPDATE orders
            SET order_status = status
            WHERE order_status IS NULL OR order_status = ''
        """)

    if "delivery_date" in order_columns:
        cursor.execute("""
            UPDATE orders
            SET actual_delivery_date = delivery_date
            WHERE actual_delivery_date IS NULL
               OR actual_delivery_date = ''
        """)

    conn.commit()
    conn.close()


# ==========================================
# 3. ORDER FUNCTIONS
# ==========================================

def get_order(order_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM orders
        WHERE UPPER(order_id) = UPPER(?)
    """, (order_id,))

    result = cursor.fetchone()
    conn.close()

    if result is None:
        return None

    order = dict(result)

    # Keep both old and new field names compatible.
    order["order_status"] = (
        order.get("order_status") or order.get("status") or "Processing"
    )

    order["actual_delivery_date"] = (
        order.get("actual_delivery_date")
        or order.get("delivery_date")
    )

    return order


def get_all_orders():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM orders")

    orders = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return orders


def add_order(
    order_id,
    customer_name,
    product_name,
    amount,
    status="Processing",
    delivery_date=""
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO orders (
            order_id,
            customer_name,
            product_name,
            amount,
            status,
            delivery_date,
            order_status,
            actual_delivery_date
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        order_id,
        customer_name,
        product_name,
        amount,
        status,
        delivery_date,
        status,
        delivery_date
    ))

    conn.commit()
    conn.close()


def update_order_status(order_id, status):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE orders
        SET status = ?, order_status = ?
        WHERE order_id = ?
    """, (status, status, order_id))

    conn.commit()
    updated = cursor.rowcount > 0
    conn.close()

    return updated


# ==========================================
# 4. RETURN REQUEST FUNCTIONS
# ==========================================

def create_return_request(order_id, reason):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO return_requests
        (order_id, reason, status, created_at)
        VALUES (?, ?, 'Pending', ?)
    """, (
        order_id,
        reason,
        datetime.now().isoformat()
    ))

    return_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return return_id


def get_existing_return_request(order_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM return_requests
        WHERE order_id = ?
          AND status = 'Pending'
        ORDER BY return_id DESC
        LIMIT 1
    """, (order_id,))

    result = cursor.fetchone()
    conn.close()

    return dict(result) if result else None


def get_return_request(return_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM return_requests
        WHERE return_id = ?
    """, (return_id,))

    result = cursor.fetchone()
    conn.close()

    return dict(result) if result else None


def get_all_returns():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM return_requests
        ORDER BY return_id DESC
    """)

    results = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return results


def update_return_status(return_id, status):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE return_requests
        SET status = ?
        WHERE return_id = ?
    """, (status, return_id))

    conn.commit()
    updated = cursor.rowcount > 0
    conn.close()

    return updated


# ==========================================
# 5. CANCELLATION FUNCTIONS
# ==========================================

def create_cancellation(order_id, reason):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO cancellations
        (order_id, reason, status, created_at)
        VALUES (?, ?, 'Pending', ?)
    """, (
        order_id,
        reason,
        datetime.now().isoformat()
    ))

    cancellation_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return cancellation_id


def create_cancellation_request(order_id, reason):
    return create_cancellation(order_id, reason)


def get_existing_cancellation(order_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM cancellations
        WHERE order_id = ?
        ORDER BY cancellation_id DESC
        LIMIT 1
    """, (order_id,))

    result = cursor.fetchone()
    conn.close()

    return dict(result) if result else None


def get_all_cancellations():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM cancellations
        ORDER BY cancellation_id DESC
    """)

    results = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return results


def update_cancellation_status(cancellation_id, status):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE cancellations
        SET status = ?
        WHERE cancellation_id = ?
    """, (status, cancellation_id))

    conn.commit()
    updated = cursor.rowcount > 0
    conn.close()

    return updated


# ==========================================
# 6. CUSTOMER SUPPORT FUNCTIONS
# ==========================================

def create_ticket(customer_name, email, subject, description):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO support_tickets (
            customer_name,
            email,
            subject,
            description,
            status,
            created_at
        )
        VALUES (?, ?, ?, ?, 'Open', ?)
    """, (
        customer_name,
        email,
        subject,
        description,
        datetime.now().isoformat()
    ))

    ticket_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return ticket_id


def create_support_ticket(customer_name, email, subject, description):
    return create_ticket(
        customer_name,
        email,
        subject,
        description
    )


def get_ticket(ticket_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM support_tickets
        WHERE ticket_id = ?
    """, (ticket_id,))

    result = cursor.fetchone()
    conn.close()

    return dict(result) if result else None


def get_support_ticket(ticket_id):
    return get_ticket(ticket_id)


def get_all_tickets():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM support_tickets
        ORDER BY ticket_id DESC
    """)

    results = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return results


def get_all_support_tickets():
    return get_all_tickets()


def update_ticket_status(ticket_id, status):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE support_tickets
        SET status = ?
        WHERE ticket_id = ?
    """, (status, ticket_id))

    conn.commit()
    updated = cursor.rowcount > 0
    conn.close()

    return updated


def update_support_ticket_status(ticket_id, status):
    return update_ticket_status(ticket_id, status)


# ==========================================
# 7. DASHBOARD STATISTICS
# ==========================================

def get_ticket_statistics():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Open' THEN 1 ELSE 0 END) AS open,
            SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END)
                AS in_progress,
            SUM(CASE WHEN status = 'Resolved' THEN 1 ELSE 0 END)
                AS resolved
        FROM support_tickets
    """)

    result = dict(cursor.fetchone())
    conn.close()

    for key in ("open", "in_progress", "resolved"):
        result[key] = result[key] or 0

    return result


# ==========================================
# 8. INITIALIZE DATABASE
# ==========================================

setup_database()

if __name__ == "__main__":
    print("ShopEasy database initialized successfully!")
