"""
Module: custom_logic.py
Description: Implements custom business logic, modular functions, and analytical calculations.
Author: Yaren Suludag

Key Responsibilities:
1. Define explicit control flows (if/else conditions, loops) for business rules.
2. Calculate custom KPIs (e.g., Delivery Delay Days, Order Status Flags, RFM Segmentation scores).
3. Return results that the Streamlit dashboard can display.
"""

import pandas as pd


def calculate_delivery_delay(actual_date, estimated_date):
    """
    Calculate the difference between actual and estimated
    delivery dates in days.
    """

    actual_date = pd.to_datetime(
        actual_date, errors="coerce"
    )

    estimated_date = pd.to_datetime(
        estimated_date, errors="coerce"
    )

    delay = (actual_date - estimated_date).dt.days

    return delay


def classify_delivery_status(delay_days):
    """
    Classify deliveries as Early, On Time or Delayed.
    """

    statuses = []

    for delay in delay_days:

        if pd.isna(delay):
            status = "Unknown"

        elif delay < 0:
            status = "Early"

        elif delay == 0:
            status = "On Time"

        else:
            status = "Delayed"

        statuses.append(status)

    return pd.Series(
        statuses,
        index=delay_days.index,
        name="delivery_status"
    )


def ranks_to_scores(ranks):
    """Turn percentile ranks (0-1) into scores from 1 to 5."""
    scores = []
    for rank in ranks:
        scores.append(max(1, min(5, int(rank * 5) + 1)))
    return scores


def calculate_rfm(orders, order_items, customers,
                  analysis_date=None):
    """
    Calculate Recency, Frequency and Monetary values
    for each unique customer.
    """

    # Check required columns
    required_orders = [
        "order_id",
        "customer_id",
        "order_purchase_timestamp",
        "order_status"
    ]

    required_items = ["order_id", "price"]

    required_customers = [
        "customer_id",
        "customer_unique_id"
    ]

    for column in required_orders:
        if column not in orders.columns:
            raise ValueError(f"Missing orders column: {column}")

    for column in required_items:
        if column not in order_items.columns:
            raise ValueError(f"Missing order_items column: {column}")

    for column in required_customers:
        if column not in customers.columns:
            raise ValueError(f"Missing customers column: {column}")

    # Keep only delivered orders
    delivered_orders = orders[
        orders["order_status"] == "delivered"
    ].copy()

    delivered_orders["order_purchase_timestamp"] = pd.to_datetime(
        delivered_orders["order_purchase_timestamp"],
        errors="coerce"
    )

    delivered_orders = delivered_orders.dropna(
        subset=["order_purchase_timestamp"]
    )

    # Return an empty result if there are no valid orders
    if delivered_orders.empty:
        return pd.DataFrame(
            columns=[
                "customer_unique_id",
                "Recency",
                "Frequency",
                "Monetary",
                "R_Score",
                "F_Score",
                "M_Score",
                "RFM_Score",
                "Segment"
            ]
        )

    # Calculate total price for each order
    order_totals = (
        order_items.groupby("order_id")["price"]
        .sum()
        .reset_index(name="order_total")
    )

    # Join orders with customers
    customer_orders = delivered_orders.merge(
        customers[["customer_id", "customer_unique_id"]],
        on="customer_id",
        how="inner"
    )

    # Join order totals
    customer_orders = customer_orders.merge(
        order_totals,
        on="order_id",
        how="left"
    )

    customer_orders["order_total"] = (
        customer_orders["order_total"].fillna(0)
    )

    # Set analysis date
    if analysis_date is None:
        analysis_date = (
            customer_orders["order_purchase_timestamp"].max()
            + pd.Timedelta(days=1)
        )
    else:
        analysis_date = pd.to_datetime(analysis_date)

    # Calculate RFM values
    rfm = customer_orders.groupby(
        "customer_unique_id"
    ).agg(
        LastPurchase=("order_purchase_timestamp", "max"),
        Frequency=("order_id", "nunique"),
        Monetary=("order_total", "sum")
    ).reset_index()

    # Recency = days since the last purchase (one fast subtraction for all rows)
    rfm.insert(1, "Recency", (analysis_date - rfm.pop("LastPurchase")).dt.days)

    # Calculate RFM scores using loops
    rfm["R_Score"] = 0
    rfm["F_Score"] = 0
    rfm["M_Score"] = 0

    recency_rank = rfm["Recency"].rank(
        ascending=False, pct=True
    )

    frequency_rank = rfm["Frequency"].rank(
        ascending=True, pct=True
    )

    monetary_rank = rfm["Monetary"].rank(
        ascending=True, pct=True
    )

    rfm["R_Score"] = ranks_to_scores(recency_rank)
    rfm["F_Score"] = ranks_to_scores(frequency_rank)
    rfm["M_Score"] = ranks_to_scores(monetary_rank)

    # Calculate total RFM score
    rfm["RFM_Score"] = (
        rfm["R_Score"]
        + rfm["F_Score"]
        + rfm["M_Score"]
    )

    # Assign customer segments
    segments = []

    for score in rfm["RFM_Score"]:

        if score >= 13:
            segment = "Champions"

        elif score >= 10:
            segment = "Loyal Customers"

        elif score >= 7:
            segment = "Potential Customers"

        elif score >= 5:
            segment = "At Risk"

        else:
            segment = "Needs Attention"

        segments.append(segment)

    rfm["Segment"] = segments

    return rfm
