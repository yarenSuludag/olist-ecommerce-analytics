"""
Module: check_database.py
Description: Prints the row count of each table in olist.db.
Author: Yaren Suludag
"""


import sqlite3

from scripts.sql_manager import DB_PATH

conn = sqlite3.connect(DB_PATH)

cursor = conn.cursor()

tables = [
    "orders",
    "customers",
    "order_items",
    "order_payments",
    "order_reviews",
    "products",
    "category_translation",
    "users",
    "user_actions"
]

print("DATABASE TABLE CHECK")
print("-" * 40)

for table in tables:

    cursor.execute(
        f"SELECT COUNT(*) FROM {table}"
    )

    count = cursor.fetchone()[0]

    print(f"{table}: {count} rows")

conn.close()