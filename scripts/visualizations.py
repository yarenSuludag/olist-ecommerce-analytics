"""
Module: visualizations.py
Description: Ten Matplotlib and Seaborn charts used by the dashboard.
Author: Yaren Suludag

Key Responsibilities:
1. Keep one colour palette and chart style.
2. Draw distribution, category and trend charts.
3. Return each figure so that app.py can display it.
"""

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

from scripts.custom_logic import (
    calculate_delivery_delay,
    classify_delivery_status
)

COLORS = {
    "navy": "#172B4D",
    "teal": "#20A39E",
    "blue": "#4C78A8",
    "coral": "#F26B5B",
    "gold": "#F2C14E",
    "purple": "#8E7DBE",
    "green": "#5B9A8B",
    "background": "#F7F9FC",
    "text": "#263445",
    "muted": "#8492A6",
    "grid": "#E8EDF3",
    "white": "#FFFFFF",
}

PALETTE = [
    COLORS["teal"],
    COLORS["blue"],
    COLORS["coral"],
    COLORS["gold"],
    COLORS["purple"],
    COLORS["green"],
]


def apply_dashboard_style():
    """Apply a consistent style to all dashboard charts."""

    sns.set_theme(
        style="whitegrid",
        context="notebook",
        font_scale=1.0
    )

    plt.rcParams.update({
        "figure.facecolor": COLORS["background"],
        "axes.facecolor": COLORS["white"],
        "axes.edgecolor": COLORS["grid"],
        "axes.labelcolor": COLORS["text"],
        "text.color": COLORS["text"],
        "xtick.color": COLORS["muted"],
        "ytick.color": COLORS["muted"],
        "grid.color": COLORS["grid"],
        "grid.linewidth": 0.8,
        "axes.titleweight": "bold",
        "font.family": "DejaVu Sans",
        "figure.dpi": 120,
    })


def style_chart(fig, ax, title, subtitle=None):
    """Apply common formatting to a chart."""

    apply_dashboard_style()

    ax.set_title(
        title,
        loc="left",
        fontsize=15,
        fontweight="bold",
        color=COLORS["navy"],
        pad=22
    )

    if subtitle:
        ax.text(
            0,
            1.02,
            subtitle,
            transform=ax.transAxes,
            fontsize=9,
            color=COLORS["muted"],
            va="bottom"
        )

    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)

    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)

    ax.spines["bottom"].set_color(COLORS["grid"])

    fig.tight_layout(pad=2)


# ---------------------------------------------------------
# 2. ORDER STATUS DISTRIBUTION
# ---------------------------------------------------------

def plot_order_status(orders):
    """Create a horizontal bar chart of order statuses."""

    apply_dashboard_style()

    status_counts = (
        orders["order_status"]
        .value_counts()
        .sort_values(ascending=True)
    )

    fig, ax = plt.subplots(figsize=(10, 5))

    bars = ax.barh(
        status_counts.index,
        status_counts.values,
        color=COLORS["teal"],
        height=0.62
    )

    total = status_counts.sum()

    for bar, value in zip(bars, status_counts.values):
        percentage = value / total * 100

        ax.text(
            bar.get_width() + total * 0.008,
            bar.get_y() + bar.get_height() / 2,
            f"{value:,.0f}  ({percentage:.1f}%)",
            va="center",
            fontsize=9,
            color=COLORS["text"]
        )

    ax.set_xlabel("Number of Orders", labelpad=10)
    ax.set_ylabel("")

    ax.set_xlim(0, status_counts.max() * 1.25)

    style_chart(
        fig,
        ax,
        "Order Status Distribution",
        "Overview of order processing outcomes"
    )

    return fig


# ---------------------------------------------------------
# 3. PAYMENT METHOD DISTRIBUTION
# ---------------------------------------------------------

def plot_payment_types(payments):
    """Create a donut chart of payment methods."""

    apply_dashboard_style()

    payment_counts = payments["payment_type"].value_counts()

    fig, ax = plt.subplots(figsize=(8, 6))

    colors = [
        COLORS["teal"],
        COLORS["blue"],
        COLORS["coral"],
        COLORS["gold"],
        COLORS["purple"],
    ]

    wedges, _ = ax.pie(
        payment_counts.values,
        startangle=90,
        counterclock=False,
        colors=colors[:len(payment_counts)],
        wedgeprops={
            "width": 0.38,
            "edgecolor": COLORS["white"],
            "linewidth": 3
        }
    )

    ax.text(
        0,
        0.08,
        f"{payment_counts.sum():,}",
        ha="center",
        va="center",
        fontsize=22,
        fontweight="bold",
        color=COLORS["navy"]
    )

    ax.text(
        0,
        -0.15,
        "Payments",
        ha="center",
        va="center",
        fontsize=10,
        color=COLORS["muted"]
    )

    legend_labels = [
        f"{name.replace('_', ' ').title()}  ({value:,})"
        for name, value in payment_counts.items()
    ]

    ax.legend(
        wedges,
        legend_labels,
        title="Payment Methods",
        loc="center left",
        bbox_to_anchor=(0.95, 0.5),
        frameon=False,
        fontsize=9
    )

    ax.set_title(
        "Payment Method Mix",
        loc="left",
        fontsize=15,
        fontweight="bold",
        color=COLORS["navy"],
        pad=20
    )

    fig.tight_layout(pad=2)

    return fig


# ---------------------------------------------------------
# 4. CUSTOMER REVIEW SCORES
# ---------------------------------------------------------

def plot_review_scores(reviews):
    """Create a bar chart showing customer review scores."""

    apply_dashboard_style()

    score_counts = (
        reviews["review_score"]
        .value_counts()
        .reindex([1, 2, 3, 4, 5], fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(9, 5))

    score_colors = [
        COLORS["coral"],
        "#E99A78",
        COLORS["gold"],
        "#83B7AE",
        COLORS["teal"],
    ]

    bars = ax.bar(
        score_counts.index.astype(str),
        score_counts.values,
        color=score_colors,
        width=0.58
    )

    total = score_counts.sum()

    for bar, value in zip(bars, score_counts.values):
        percentage = value / total * 100

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + total * 0.006,
            f"{value:,.0f}\n{percentage:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            color=COLORS["text"]
        )

    ax.set_xlabel("Review Score", labelpad=10)
    ax.set_ylabel("Number of Reviews", labelpad=10)

    ax.set_ylim(0, score_counts.max() * 1.22)

    style_chart(
        fig,
        ax,
        "Customer Review Score Distribution",
        "Distribution of customer ratings from 1 to 5"
    )

    return fig

def plot_sales_by_category(category_data):
    """Compare sales revenue across product categories."""

    df = category_data.copy()
    df = df.sort_values("total_sales", ascending=True)

    fig, ax = plt.subplots(figsize=(11, 7))

    bars = ax.barh(
        df["category"],
        df["total_sales"],
        color=COLORS["teal"],
        height=0.65
    )

    for bar in bars:
        width = bar.get_width()
        ax.text(
            width,
            bar.get_y() + bar.get_height() / 2,
            f" {width:,.0f}",
            va="center",
            fontsize=9,
            color=COLORS["text"]
        )

    ax.set_xlabel("Total Sales (BRL)")
    ax.set_ylabel("Product Category")

    style_chart(
        fig,
        ax,
        "Top Product Categories by Sales",
        "Revenue generated by each product category"
    )

    ax.grid(axis="x", alpha=0.3)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()

    return fig


def plot_monthly_sales(monthly_data):
    """Show monthly sales revenue and order trends."""

    df = monthly_data.copy()
    df = df.sort_values("month")

    fig, ax1 = plt.subplots(figsize=(12, 6))

    ax1.plot(
        df["month"],
        df["total_sales"],
        color=COLORS["teal"],
        marker="o",
        linewidth=2.5,
        markersize=5,
        label="Sales Revenue"
    )

    ax1.set_ylabel("Sales Revenue (BRL)", color=COLORS["teal"])
    ax1.tick_params(axis="y", labelcolor=COLORS["teal"])
    ax1.set_xlabel("Month")

    ax2 = ax1.twinx()
    ax2.bar(
        df["month"],
        df["total_orders"],
        color=COLORS["gold"],
        alpha=0.25,
        label="Number of Orders"
    )

    ax2.set_ylabel("Number of Orders")
    ax2.tick_params(axis="y")

    ax1.tick_params(axis="x", rotation=45)

    style_chart(
        fig,
        ax1,
        "Monthly Sales Performance",
        "Monthly revenue and order volume for delivered orders"
    )

    ax1.grid(axis="y", alpha=0.3)
    ax1.grid(axis="x", visible=False)

    fig.tight_layout()

    return fig


def plot_customer_spending_segments(segment_data):
    """Compare customer counts and average spending by segment."""

    df = segment_data.copy()

    segment_order = [
        "Low Spenders",
        "Medium Spenders",
        "High Spenders",
        "Premium Spenders"
    ]

    df["spending_segment"] = pd.Categorical(
        df["spending_segment"],
        categories=segment_order,
        ordered=True
    )

    df = df.sort_values("spending_segment")

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.barh(
        df["spending_segment"].astype(str),
        df["customer_count"],
        color=[
            COLORS["blue"],
            COLORS["teal"],
            COLORS["purple"],
            COLORS["coral"]
        ],
        height=0.6
    )

    for bar, average in zip(bars, df["average_spending"]):
        width = bar.get_width()

        ax.text(
            width,
            bar.get_y() + bar.get_height() / 2,
            f"  {width:,.0f} customers  |  Avg. spend: R$ {average:,.2f}",
            va="center",
            fontsize=9,
            color=COLORS["text"]
        )

    ax.set_xlabel("Number of Customers")
    ax.set_ylabel("Customer Segment")

    style_chart(
        fig,
        ax,
        "Customer Spending Segments",
        "Customer distribution and average spending by segment"
    )

    ax.grid(axis="x", alpha=0.3)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()

    return fig

def plot_orders_by_state(customers, top_n=10):
    """
    Display the states with the highest number of customer orders.
    """

    state_counts = (
        customers["customer_state"]
        .dropna()
        .value_counts()
        .head(top_n)
        .sort_values()
    )

    total_orders = customers["customer_state"].notna().sum()

    fig, ax = plt.subplots(figsize=(12, 7))

    bars = ax.barh(
        state_counts.index,
        state_counts.values,
        color=COLORS["teal"],
        height=0.65
    )

    for bar, value in zip(bars, state_counts.values):
        percentage = value / total_orders * 100

        ax.text(
            value,
            bar.get_y() + bar.get_height() / 2,
            f"  {value:,} ({percentage:.1f}%)",
            va="center",
            fontsize=10,
            color=COLORS["text"]
        )

    style_chart(
        fig,
        ax,
        "Orders by Customer State",
        "Top 10 Brazilian states by customer order records"
    )

    ax.set_xlabel("Number of Orders")
    ax.set_ylabel("Customer State")

    return fig


def plot_delivery_performance(orders):
    """
    Display the distribution of delivery performance categories.
    """

    delay_days = calculate_delivery_delay(
        orders["order_delivered_customer_date"],
        orders["order_estimated_delivery_date"]
    )

    delivery_status = classify_delivery_status(delay_days)

    status_order = [
        "Early",
        "On Time",
        "Delayed",
        "Unknown"
    ]

    status_counts = (
        delivery_status.value_counts()
        .reindex(status_order, fill_value=0)
    )

    total_orders = len(orders)

    colors = [
        COLORS["green"],
        COLORS["teal"],
        COLORS["coral"],
        COLORS["muted"]
    ]

    fig, ax = plt.subplots(figsize=(12, 7))

    bars = ax.bar(
        status_counts.index,
        status_counts.values,
        color=colors,
        width=0.6
    )

    for bar, value in zip(bars, status_counts.values):
        percentage = value / total_orders * 100

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:,}\n({percentage:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=10,
            color=COLORS["text"]
        )

    style_chart(
        fig,
        ax,
        "Delivery Performance Analysis",
        "Distribution of early, on-time, delayed and unknown deliveries"
    )

    ax.set_xlabel("Delivery Status")
    ax.set_ylabel("Number of Orders")

    return fig


def plot_review_by_delivery(data):
    """Box plot of review scores for each delivery status."""
    apply_dashboard_style()
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.boxplot(data=data, x="delivery_status", y="review_score",
                order=["Early", "On Time", "Delayed"], color=COLORS["teal"],
                showmeans=True, ax=ax)
    ax.set_xlabel("Delivery Status")
    ax.set_ylabel("Review Score")
    style_chart(fig, ax, "Review Score by Delivery Status")
    return fig


def plot_price_distribution(items):
    """Histogram of item prices (the highest 1% is hidden to keep it readable)."""
    apply_dashboard_style()
    prices = items["price"]
    fig, ax = plt.subplots(figsize=(12, 4.5))
    sns.histplot(prices[prices <= prices.quantile(0.99)], bins=40,
                 color=COLORS["blue"], ax=ax)
    ax.set_xlabel("Item Price (BRL)")
    ax.set_ylabel("Number of Items")
    style_chart(fig, ax, "Price Distribution")
    return fig


def plot_correlation(numbers):
    """Heatmap of the correlation between numeric columns."""
    apply_dashboard_style()
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.heatmap(numbers.corr(), annot=True, fmt=".2f", cmap="vlag",
                vmin=-1, vmax=1, ax=ax)
    ax.set_title("Correlation Heatmap")
    fig.tight_layout()
    return fig


def plot_correlation(numbers):
    """Heatmap of the correlation between numeric columns."""
    apply_dashboard_style()
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.heatmap(numbers.corr(), annot=True, fmt=".2f", cmap="vlag",
                vmin=-1, vmax=1, ax=ax)
    ax.set_title("Correlation Heatmap")
    fig.tight_layout()
    return fig
