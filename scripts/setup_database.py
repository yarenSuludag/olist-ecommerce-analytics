"""
Module: setup_database.py
Description: Creates olist.db and loads the cleaned CSV data into it.
Author: Yaren Suludag

Run: python -m scripts.setup_database
"""

from scripts.data_loader import load_olist_data
from scripts.sql_manager import (ALLOWED_TABLES, execute_query,
                                 initialize_database, save_dataframe_to_sql)


def build_database():
    """Create the app tables, then load the Olist tables if any is missing."""
    initialize_database()
    found = execute_query("SELECT name FROM sqlite_master WHERE type = 'table'")
    if ALLOWED_TABLES <= set(found["name"]):
        return
    for name, df in load_olist_data().items():
        save_dataframe_to_sql(df, name)


if __name__ == "__main__":
    build_database()
