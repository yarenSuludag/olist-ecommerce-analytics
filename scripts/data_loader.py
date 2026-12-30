
"""
Module: data_loader.py
Description: Handles data loading, wrangling, and cleaning for the Olist E-Commerce dataset.
Author: Yaren Suludag

Key Responsibilities:
1. Read raw CSV files.
2. Clean column names, text values and duplicate rows.
3. Handle missing values without unnecessary data loss.
4. Convert date columns to datetime format.
5. Prepare datasets for analysis.
"""

from pathlib import Path
import logging

import pandas as pd


# Logging configuration
logger = logging.getLogger(__name__)


# Project directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Raw data directory
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


# CSV file names
CSV_FILES = {
    "orders": "olist_orders_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translation": "product_category_name_translation.csv"
}


# Date columns for each dataset
DATE_COLUMNS = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ],
    "order_items": [
        "shipping_limit_date"
    ],
    "order_reviews": [
        "review_creation_date",
        "review_answer_timestamp"
    ]
}


def clean_dataframe(df):
    """
    Clean column names, text values and exact duplicate rows.
    """

    df.columns = df.columns.str.strip()

    for column in df.select_dtypes(include=["object"]).columns:
        df[column] = df[column].apply(
            lambda value: value.strip()
            if isinstance(value, str) else value
        )

    df = df.drop_duplicates()

    return df


def convert_datetime_columns(df, table_name):
    """
    Convert date columns to pandas datetime format.
    Invalid date values are converted to NaT.
    """

    date_columns = DATE_COLUMNS.get(table_name, [])

    for column in date_columns:
        if column in df.columns:
            df[column] = pd.to_datetime(
                df[column],
                errors="coerce"
            )

    return df


def prepare_products(df):
    """
    Prepare product data while preserving original values.

    Missing product categories are labeled as 'Unknown'
    in a separate analysis column.
    """

    if "product_category_name" in df.columns:
        df["product_category_name_clean"] = (
            df["product_category_name"].fillna("Unknown")
        )

    return df


def load_csv(table_name):
    """
    Read and prepare one CSV file.
    """

    if table_name not in CSV_FILES:
        raise ValueError(f"Unknown table name: {table_name}")

    file_path = RAW_DATA_DIR / CSV_FILES[table_name]

    if not file_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {file_path}"
        )

    logger.info("Loading %s", table_name)

    df = pd.read_csv(
        file_path,
        encoding="utf-8",
        low_memory=False
    )

    df = clean_dataframe(df)

    df = convert_datetime_columns(df, table_name)

    if table_name == "products":
        df = prepare_products(df)

    logger.info(
        "%s loaded successfully. Shape: %s",
        table_name,
        df.shape
    )

    return df


def load_olist_data():
    """
    Load all seven Olist datasets.
    """

    data = {}

    for table_name in CSV_FILES:
        data[table_name] = load_csv(table_name)

    return data


def get_data_quality_report(data):
    """
    Create a report about missing values in all datasets.
    """

    report = []

    for table_name, df in data.items():

        for column in df.columns:

            missing_count = df[column].isna().sum()

            missing_percentage = (
                missing_count / len(df) * 100
                if len(df) > 0 else 0
            )

            report.append({
                "table": table_name,
                "column": column,
                "missing_count": missing_count,
                "missing_percentage": round(
                    missing_percentage, 2
                )
            })

    return pd.DataFrame(report)


def get_dataset_summary(data):
    """
    Return basic information about all datasets.
    """

    summary = []

    for table_name, df in data.items():

        summary.append({
            "table": table_name,
            "rows": df.shape[0],
            "columns": df.shape[1],
            "duplicate_rows": df.duplicated().sum()
        })

    return pd.DataFrame(summary)
