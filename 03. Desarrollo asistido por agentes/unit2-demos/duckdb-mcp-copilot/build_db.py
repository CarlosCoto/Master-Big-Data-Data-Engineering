"""Build data/shop.duckdb, the small online shop database the DuckDB MCP server opens.

The data is generated with a fixed seed, so every run creates the same database. It also
contains a few data quality problems on purpose, for Copilot to find.

Usage:
    uv run build_db.py
"""
import random
from datetime import date, timedelta
from pathlib import Path

import duckdb

DB_PATH = Path(__file__).parent / "data" / "shop.duckdb"
random.seed(42)

FIRST_NAMES = ["Lucía", "Hugo", "Martina", "Pablo", "Sofía", "Mateo", "Julia", "Leo", "Paula", "Daniel",
               "Inês", "João", "Camille", "Louis", "Giulia", "Marco", "Emma", "Noah", "Alba", "Iker"]
LAST_NAMES = ["García", "López", "Martín", "Sánchez", "Pereira", "Silva", "Dubois", "Moreau", "Rossi", "Bianchi"]
COUNTRIES = ["ES", "ES", "ES", "PT", "FR", "IT"]

PRODUCTS = [
    (1, "Mechanical keyboard", "peripherals", 89.90),
    (2, "Wireless mouse", "peripherals", 24.50),
    (3, "27-inch monitor", "displays", 249.00),
    (4, "USB-C hub", "accessories", 39.99),
    (5, "Laptop stand", "accessories", 29.90),
    (6, "Noise-cancelling headphones", "audio", 179.00),
    (7, "Webcam 1080p", "peripherals", 59.00),
    (8, "Desk lamp", "accessories", 34.50),
    (9, "Portable SSD 1 TB", "storage", 109.00),
    (10, "Bluetooth speaker", "audio", 69.90),
]


def build_customers() -> list[tuple]:
    customers = []
    for customer_id in range(1, 26):
        first, last = random.choice(FIRST_NAMES), random.choice(LAST_NAMES)
        email = f"{first.lower()}.{last.lower()}{customer_id}@example.com"
        signup = date(2025, 1, 1) + timedelta(days=random.randint(0, 300))
        customers.append((customer_id, f"{first} {last}", email, random.choice(COUNTRIES), signup))
    # Data quality problems: a duplicated email and a customer without country
    customers[7] = (*customers[7][:2], customers[3][2], *customers[7][3:])
    customers[12] = (*customers[12][:3], None, customers[12][4])
    return customers


def build_orders() -> list[tuple]:
    orders = []
    for order_id in range(1, 151):
        product_id, _, _, price = random.choice(PRODUCTS)
        order_date = date(2025, 3, 1) + timedelta(days=random.randint(0, 540))
        status = random.choices(["completed", "cancelled", "refunded"], weights=[85, 10, 5])[0]
        orders.append((order_id, random.randint(1, 25), product_id, order_date,
                       random.randint(1, 3), price, status))
    # Data quality problems: a negative quantity and an order from a customer that does not exist
    orders[40] = (*orders[40][:4], -2, *orders[40][5:])
    orders[90] = (orders[90][0], 999, *orders[90][2:])
    return orders


def main() -> None:
    DB_PATH.parent.mkdir(exist_ok=True)
    DB_PATH.unlink(missing_ok=True)
    with duckdb.connect(str(DB_PATH)) as con:
        con.execute("""
            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY, name VARCHAR, email VARCHAR, country VARCHAR, signup_date DATE
            )""")
        con.execute("""
            CREATE TABLE products (
                product_id INTEGER PRIMARY KEY, name VARCHAR, category VARCHAR, price DECIMAL(10, 2)
            )""")
        # No foreign keys on purpose: the bad customer_id has to fit in
        con.execute("""
            CREATE TABLE orders (
                order_id INTEGER PRIMARY KEY, customer_id INTEGER, product_id INTEGER, order_date DATE,
                quantity INTEGER, unit_price DECIMAL(10, 2), status VARCHAR
            )""")
        con.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?)", build_customers())
        con.executemany("INSERT INTO products VALUES (?, ?, ?, ?)", PRODUCTS)
        con.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", build_orders())
        for table in ["customers", "products", "orders"]:
            count = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            print(f"{table:<10} {count:>4} rows")
    print(f"Created {DB_PATH}")


if __name__ == "__main__":
    main()
