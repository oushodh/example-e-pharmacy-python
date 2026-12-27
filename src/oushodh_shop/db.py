"""The shop's own table. It holds the medicine uuid beside the shop's own price, stock and rules."""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    sku TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    oushodh_uuid TEXT NOT NULL,
    price REAL NOT NULL,
    stock INTEGER NOT NULL,
    needs_prescription INTEGER NOT NULL DEFAULT 0
);
"""

# The shop's own titles, prices and rules. The API has no prescription field: needs_prescription is the shop's call.
SEED = [
    ("NAPA-500", "Napa 500 mg, strip", "01a1ba6f-f4d6-7143-ac84-9376f520eef8", 12.00, 80, 0),
    ("ACE-500", "Ace 500 mg, strip", "01a1ba6f-f258-7524-8967-572db5b736fc", 10.00, 60, 0),
    ("SECLO-20", "Seclo 20 mg, strip", "01a1ba6f-f71d-74e9-9b5d-7078fe508a55", 70.00, 0, 0),
    ("RIVOTRIL-05", "Rivotril 0.5 mg, strip", "01a1ba6f-f6df-742e-9902-157541188bf0", 100.00, 25, 1),
]


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db


def create(path):
    """Makes the table and the first products. Safe to run at every start."""
    db = connect(path)
    db.executescript(SCHEMA)
    if db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        with db:
            db.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)", SEED)
    return db


def list_products(db):
    return db.execute("SELECT * FROM products ORDER BY title").fetchall()


def find_product(db, sku):
    return db.execute("SELECT * FROM products WHERE sku = ?", (sku,)).fetchone()


def add_product(db, product):
    """False when the SKU is taken."""
    with db:
        added = db.execute(
            "INSERT INTO products VALUES (:sku, :title, :uuid, :price, :stock, :needs_prescription)"
            " ON CONFLICT (sku) DO NOTHING",
            product,
        )
    return added.rowcount == 1


def save_uuid(db, sku, uuid):
    with db:
        db.execute("UPDATE products SET oushodh_uuid = ? WHERE sku = ?", (uuid, sku))
