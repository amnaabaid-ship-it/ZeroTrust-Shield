
import sqlite3
from pathlib import Path
from contextlib import closing

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "data" / "zero_trust.sqlite3"


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def initialize_database():

    with closing(connect()) as conn, conn:

        conn.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            stock INTEGER NOT NULL CHECK(stock >= 0),
            price INTEGER NOT NULL CHECK(price >= 0)
        );

        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id TEXT NOT NULL,
            sender TEXT NOT NULL,
            receiver TEXT NOT NULL,
            decision TEXT NOT NULL,
            trust_score INTEGER,
            reason TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """)

        conn.executemany("""
            INSERT OR IGNORE INTO products
            (name, stock, price)
            VALUES (?, ?, ?)
        """, [
            ("laptop", 12, 85000),
            ("smartphone", 25, 45000),
            ("keyboard", 40, 3500),
            ("headphones", 18, 5000),
            ("monitor", 0, 28000)
        ])

        conn.executemany("""
            INSERT OR IGNORE INTO orders
            (order_id, status)
            VALUES (?, ?)
        """, [
            ("1234", "shipped"),
            ("12345", "shipped"),
            ("12346", "processing"),
            ("12347", "delivered"),
            ("12348", "cancelled"),
            ("12349", "pending")
        ])


def load_products():

    with closing(connect()) as conn:

        rows = conn.execute(
            "SELECT name, stock, price FROM products"
        ).fetchall()

        return {
            row["name"]: {
                "stock": row["stock"],
                "price": row["price"]
            }
            for row in rows
        }


def load_orders():

    with closing(connect()) as conn:

        rows = conn.execute(
            "SELECT order_id, status FROM orders"
        ).fetchall()

        return {
            row["order_id"]: row["status"]
            for row in rows
        }


def add_product(name, stock, price):

    name = name.strip().lower()

    if not name:
        raise ValueError("Product name is required")

    with closing(connect()) as conn, conn:

        conn.execute("""
            INSERT INTO products (name, stock, price)
            VALUES (?, ?, ?)
        """, (name, int(stock), int(price)))


def update_product(name, stock, price):

    with closing(connect()) as conn, conn:

        cursor = conn.execute("""
            UPDATE products
            SET stock = ?, price = ?
            WHERE name = ?
        """, (
            int(stock),
            int(price),
            name.strip().lower()
        ))

        if cursor.rowcount != 1:
            raise ValueError("Product not found")


initialize_database()


if __name__ == "__main__":

    print("=" * 50)
    print("ZERO TRUST - SQLITE DATABASE")
    print("=" * 50)

    print("Database:", DB_PATH)
    print("Products:", len(load_products()))
    print("Orders:", len(load_orders()))

    print("Database created successfully.")
