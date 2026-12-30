
"""
Module: sql_manager.py
Description: Manages relational database integration (SQLite) and executes SQL queries.
Author: Yaren Suludag

Key Responsibilities:
1. Connect to SQLite database and ingest cleaned Pandas DataFrames into relational tables.
2. Write and execute complex SQL queries involving multi-table JOINs, GROUP BY aggregations, and CTEs.
3. Retrieve query results as DataFrames to feed the visualization layer.
"""

import sqlite3
import pandas as pd

from pathlib import Path


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

# Project directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# SQLite database path
DB_PATH = PROJECT_ROOT / "olist.db"


# Allowed database tables
ALLOWED_TABLES = {
    "orders",
    "customers",
    "order_items",
    "order_payments",
    "order_reviews",
    "products",
    "category_translation"
}


# --------------------------------------------------
# 2. DATABASE CONNECTION
# --------------------------------------------------

def get_connection():
    """
    Create and return a SQLite database connection.
    """

    connection = sqlite3.connect(
        DB_PATH,
        timeout=30
    )

    # Return rows as dictionary-like objects
    connection.row_factory = sqlite3.Row

    # Enable foreign key constraints
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# --------------------------------------------------
# 3. DATABASE INITIALIZATION
# --------------------------------------------------

def initialize_database():
    """
    Create the database tables if they do not exist.
    """

    connection = get_connection()

    try:

        connection.executescript("""

            CREATE TABLE IF NOT EXISTS users (

                user_id INTEGER PRIMARY KEY AUTOINCREMENT,

                username TEXT NOT NULL UNIQUE COLLATE NOCASE,

                password_hash TEXT NOT NULL,

                password_salt TEXT NOT NULL,

                created_at TEXT DEFAULT CURRENT_TIMESTAMP

            );


            CREATE TABLE IF NOT EXISTS user_actions (

                action_id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER,

                action TEXT NOT NULL,

                details TEXT,

                action_timestamp TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(user_id)
                    ON DELETE SET NULL

            );


            CREATE INDEX IF NOT EXISTS idx_user_actions_user_id
            ON user_actions(user_id);

        """)

        connection.commit()

    finally:
        connection.close()


# --------------------------------------------------
# 4. SAVE DATAFRAME TO SQL
# --------------------------------------------------

def save_dataframe_to_sql(df, table_name, if_exists="replace"):
    """
    Save a Pandas DataFrame into an SQLite database table.

    Parameters:
        df (pd.DataFrame): DataFrame to be saved.
        table_name (str): Name of the SQL table.
        if_exists (str): How to behave if the table exists.
                         Options: replace, append, fail.
    """

    # Validate table name
    if table_name not in ALLOWED_TABLES:
        raise ValueError(
            f"Invalid table name: {table_name}"
        )

    # Validate DataFrame
    if not isinstance(df, pd.DataFrame):
        raise TypeError(
            "Input must be a Pandas DataFrame."
        )

    # Validate insertion mode
    if if_exists not in {"replace", "append", "fail"}:
        raise ValueError(
            "Invalid if_exists option."
        )

    # Create database connection
    connection = get_connection()

    try:

        # Save DataFrame into SQL table
        df.to_sql(
            name=table_name,
            con=connection,
            if_exists=if_exists,
            index=False
        )

        connection.commit()

        print(
            f"Successfully saved {len(df)} rows "
            f"into '{table_name}'."
        )

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()

# --------------------------------------------------
# 5. EXECUTE SQL QUERIES
# --------------------------------------------------

def execute_query(query, params=None):
    """
    Execute an SQL query and return the result
    as a Pandas DataFrame.

    Parameters:
        query (str): SQL query to execute.
        params (tuple or dict): Optional query parameters.

    Returns:
        pd.DataFrame: Query results.
    """

    connection = get_connection()

    try:

        result = pd.read_sql_query(
            query,
            connection,
            params=params
        )

        return result

    finally:
        connection.close()


# --------------------------------------------------
# 6. SALES ANALYSIS BY PRODUCT CATEGORY
# --------------------------------------------------

def get_sales_by_category(limit=10):
    """
    Calculate sales performance for each product category.

    Returns:
        pd.DataFrame: Category sales statistics.
    """

    if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        raise ValueError("Limit must be a positive integer.")

    query = """

        SELECT

            COALESCE(
                ct.product_category_name_english,
                p.product_category_name,
                'Unknown'
            ) AS category,

            COUNT(*) AS total_items,

            COUNT(DISTINCT oi.order_id) AS total_orders,

            ROUND(SUM(oi.price), 2) AS total_sales

        FROM order_items oi

        LEFT JOIN products p
            ON oi.product_id = p.product_id

        LEFT JOIN category_translation ct
            ON p.product_category_name = ct.product_category_name

        GROUP BY category

        HAVING SUM(oi.price) > 0

        ORDER BY total_sales DESC

        LIMIT ?

    """

    return execute_query(query, (limit,))

# --------------------------------------------------
# 7. MONTHLY SALES TREND ANALYSIS
# --------------------------------------------------

def get_monthly_sales_trend():
    """
    Calculate monthly sales performance
    using delivered orders only.
    """

    query = """

        SELECT

            strftime(
                '%Y-%m',
                o.order_purchase_timestamp
            ) AS month,

            COUNT(DISTINCT o.order_id) AS total_orders,

            ROUND(SUM(oi.price), 2) AS total_sales,

            ROUND(
                SUM(oi.price) / COUNT(DISTINCT o.order_id),
                2
            ) AS average_order_value

        FROM orders o

        INNER JOIN order_items oi
            ON o.order_id = oi.order_id

        WHERE o.order_status = 'delivered'

        GROUP BY month

        ORDER BY month ASC

    """

    return execute_query(query)


# --------------------------------------------------
# 8. TOP CUSTOMERS ANALYSIS USING CTE
# --------------------------------------------------

def get_top_customers(limit=10):
    """
    Find the customers with the highest total spending
    using a Common Table Expression (CTE).
    """

    if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        raise ValueError("Limit must be a positive integer.")

    query = """

        WITH customer_spending AS (

            SELECT

                c.customer_unique_id,

                COUNT(DISTINCT o.order_id) AS total_orders,

                ROUND(SUM(oi.price), 2) AS total_spent

            FROM customers c

            INNER JOIN orders o
                ON c.customer_id = o.customer_id

            INNER JOIN order_items oi
                ON o.order_id = oi.order_id

            WHERE o.order_status = 'delivered'

            GROUP BY c.customer_unique_id

        )

        SELECT

            customer_unique_id,

            total_orders,

            total_spent

        FROM customer_spending

        ORDER BY total_spent DESC

        LIMIT ?

    """

    return execute_query(query, (limit,))

# --------------------------------------------------
# 9. CUSTOMER SPENDING SEGMENTATION
# --------------------------------------------------

def get_customer_spending_segments():

    """
    Segment customers based on their total spending
    using SQL CASE WHEN and HAVING.
    """

    query = """

        WITH customer_spending AS (

            SELECT

                c.customer_unique_id,

                SUM(oi.price) AS total_spent

            FROM customers c

            INNER JOIN orders o
                ON c.customer_id = o.customer_id

            INNER JOIN order_items oi
                ON o.order_id = oi.order_id

            WHERE o.order_status = 'delivered'

            GROUP BY c.customer_unique_id

        ),

        customer_segments AS (

            SELECT

                customer_unique_id,

                total_spent,

                CASE

                    WHEN total_spent < 100
                        THEN 'Low Spenders'

                    WHEN total_spent < 500
                        THEN 'Medium Spenders'

                    WHEN total_spent < 1000
                        THEN 'High Spenders'

                    ELSE 'Premium Spenders'

                END AS spending_segment

            FROM customer_spending

        )

        SELECT

            spending_segment,

            COUNT(*) AS customer_count,

            ROUND(AVG(total_spent), 2) AS average_spending,

            ROUND(SUM(total_spent), 2) AS total_revenue

        FROM customer_segments

        GROUP BY spending_segment

        HAVING COUNT(*) >= 10

        ORDER BY average_spending DESC

    """

    return execute_query(query)


# --------------------------------------------------
# 10. USER MANAGEMENT - CREATE AND READ
# --------------------------------------------------

import hashlib
import secrets


def create_user(username, password):
    """
    Create a new user with a securely hashed password.
    """

    if not isinstance(username, str) or not username.strip():
        raise ValueError("Username cannot be empty.")

    if not isinstance(password, str) or len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")

    username = username.strip()

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200000
    ).hex()

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            INSERT INTO users (
                username,
                password_hash,
                password_salt
            )
            VALUES (?, ?, ?)
            """,
            (username, password_hash, salt)
        )

        connection.commit()

        return cursor.lastrowid

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()


def get_user_by_username(username):
    """
    Retrieve a user without exposing password information.
    """

    connection = get_connection()

    try:

        result = pd.read_sql_query(
            """
            SELECT
                user_id,
                username,
                created_at
            FROM users
            WHERE username = ?
            """,
            connection,
            params=(username,)
        )

        return result

    finally:
        connection.close()

# --------------------------------------------------
# 11. USER MANAGEMENT - UPDATE AND DELETE
# --------------------------------------------------

def update_username(user_id, new_username):
    """
    Update the username of an existing user.
    """
    if not isinstance(new_username, str) or not new_username.strip():
        raise ValueError("New username cannot be empty.")

    new_username = new_username.strip()

    connection = get_connection()
    try:
        cursor = connection.execute(
            """
            UPDATE users
            SET username = ?
            WHERE user_id = ?
            """,
            (new_username, user_id)
        )
        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_user(user_id):
    """
    Delete a user from the database.
    """
    connection = get_connection()
    try:
        cursor = connection.execute(
            """
            DELETE FROM users
            WHERE user_id = ?
            """,
            (user_id,)
        )
        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()        


# --------------------------------------------------
# 12. USER ACTIONS - CREATE AND READ
# --------------------------------------------------

def log_user_action(user_id, action, details=None):
    """
    Save a user's activity to the database.
    """
    if not isinstance(action, str) or not action.strip():
        raise ValueError("Action cannot be empty.")

    connection = get_connection()
    try:
        cursor = connection.execute(
            """
            INSERT INTO user_actions (user_id, action, details)
            VALUES (?, ?, ?)
            """,
            (user_id, action.strip(), details)
        )
        connection.commit()
        return cursor.lastrowid

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_user_actions(user_id=None, limit=100):
    """
    Retrieve user activity records.
    If user_id is provided, return only that user's activities.
    """
    if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        raise ValueError("Limit must be a positive integer.")

    connection = get_connection()
    try:
        query = """
            SELECT
                user_actions.action_id,
                user_actions.user_id,
                users.username,
                user_actions.action,
                user_actions.details,
                user_actions.action_timestamp
            FROM user_actions
            LEFT JOIN users
                ON user_actions.user_id = users.user_id
        """

        if user_id is not None:
            query += " WHERE user_actions.user_id = ?"

        query += " ORDER BY user_actions.action_timestamp DESC LIMIT ?"

        params = (user_id, limit) if user_id is not None else (limit,)

        return pd.read_sql_query(query, connection, params=params)

    finally:
        connection.close()        

