"""
Module: app.py
Description: Streamlit dashboard that connects data loading, business logic,
SQL queries and charts.
Author: Yaren Suludag

Key Responsibilities:
1. Register, sign in and sign out users.
2. Apply sidebar filters to the data.
3. Show the dashboard pages, KPI cards, charts and tables.
4. Record user actions in the activity log.
"""
import hashlib
import hmac
import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from scripts import sql_manager as db
from scripts import visualizations as viz
from scripts.custom_logic import (calculate_delivery_delay, calculate_rfm,
                                  classify_delivery_status)
from scripts.data_loader import get_data_quality_report, load_olist_data
from scripts.setup_database import build_database

st.set_page_config(page_title="Olist Analytics", page_icon="📦", layout="wide")
st.markdown("""<style>
.block-container {padding-top:3.5rem; max-width:1350px;}
.banner {background:linear-gradient(120deg,#172B4D,#1F6F78); padding:28px 32px;
    border-radius:18px; margin-bottom:22px;}
.banner h1 {color:white; font-size:2.1rem; margin:0; padding:0;}
.banner p {color:#D5E3F0; margin:8px 0 0;}
[data-testid="stMetric"] {background:white; border-top:4px solid #20A39E; border-radius:14px;
    padding:18px 20px; box-shadow:0 6px 18px rgba(23,43,77,.09); transition:transform .15s;}
[data-testid="stMetric"]:hover {transform:translateY(-3px);}
[data-testid="stSidebar"] {background:#172B4D;}
[data-testid="stSidebar"] :is(h1,h2,h3,label p,[data-testid="stMarkdownContainer"] p,
    [data-testid="stCaptionContainer"]) {color:#E8EEF7;}
[data-testid="stSidebar"] .stButton button {background:#20A39E; border:0; width:100%;}
[data-testid="stImage"] img, [data-testid="stForm"] {border-radius:14px;}
[data-testid="stForm"] {background:white;}
</style>""", unsafe_allow_html=True)


def banner(title, text):
    st.markdown(f'<div class="banner"><h1>{title}</h1><p>{text}</p></div>',
                unsafe_allow_html=True)


def show(plot, frame):
    """Draw a chart, or explain why there is none."""
    if frame.empty:
        st.info("No data for these filters. Widen the date range or clear a filter.")
        return
    fig = plot(frame)
    st.pyplot(fig)
    plt.close(fig)  # free memory, because Streamlit reruns often


def table(frame):
    st.dataframe(frame, hide_index=True)


# ---------- Authentication ----------
def check_password(username, password):
    """Hash the typed password with the stored salt and compare the results."""
    connection = db.get_connection()
    try:
        row = connection.execute(
            "SELECT password_hash, password_salt FROM users WHERE username = ?",
            (username,)).fetchone()
    finally:
        connection.close()
    if row is None:
        return False
    typed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                row["password_salt"].encode("utf-8"), 200000).hex()
    return hmac.compare_digest(typed, row["password_hash"])


def login_page():
    _, middle, _ = st.columns([1, 2, 1])
    with middle:
        banner("Olist Analytics", "Sales, customers and delivery performance")
        sign_in, register = st.tabs(["Sign in", "Create account"])
        with sign_in, st.form("login"):
            name = st.text_input("Username").strip()
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Sign in"):
                if check_password(name, password):
                    user = db.get_user_by_username(name).iloc[0]
                    st.session_state.user = {"id": int(user["user_id"]),
                                             "name": user["username"]}
                    db.log_user_action(int(user["user_id"]), "login")
                    st.rerun()
                st.error("Wrong username or password.")
        with register, st.form("register"):
            name = st.text_input("New username").strip()
            password = st.text_input("New password (8+ characters)", type="password")
            repeat = st.text_input("Repeat password", type="password")
            if st.form_submit_button("Create account"):
                if password != repeat:
                    st.error("Passwords do not match.")
                else:
                    try:
                        new_id = db.create_user(name, password)
                        db.log_user_action(new_id, "register")
                        st.success("Account created. You can sign in now.")
                    except ValueError as error:
                        st.error(str(error))
                    except sqlite3.IntegrityError:
                        st.error("This username is taken.")


# ---------- Data ----------
@st.cache_resource(show_spinner="Preparing the database (first run only)...")
def setup():
    build_database()


@st.cache_resource(show_spinner="Loading data...")  # shared, not copied on each click
def get_data():
    data = load_olist_data()
    items = data["order_items"].merge(
        data["products"][["product_id", "product_category_name"]],
        on="product_id", how="left")
    items = items.merge(data["category_translation"],
                        on="product_category_name", how="left")
    items["category"] = (items["product_category_name_english"]
                         .fillna(items["product_category_name"]).fillna("Unknown"))
    data["order_items"] = items
    return data


@st.cache_data(show_spinner="Calculating RFM segments...")
def get_rfm(orders, items, customers):
    return calculate_rfm(orders, items, customers)


def sidebar_filters(data):
    """Return the orders, items, payments and customers that match the filters."""
    orders, customers = data["orders"], data["customers"]
    items, payments = data["order_items"], data["order_payments"]
    st.sidebar.subheader("Filters")
    dates = orders["order_purchase_timestamp"].dt.date
    chosen = st.sidebar.date_input("Purchase dates", (dates.min(), dates.max()),
                                   dates.min(), dates.max())
    # While the user is still picking, only one date exists
    start, end = chosen if len(chosen) == 2 else (dates.min(), dates.max())
    st.sidebar.caption("An empty box means everything is included.")
    statuses = st.sidebar.multiselect("Order status",
                                      sorted(orders["order_status"].unique()))
    states = st.sidebar.multiselect("Customer state",
                                    sorted(customers["customer_state"].unique()))
    methods = st.sidebar.multiselect("Payment type",
                                     sorted(payments["payment_type"].unique()))
    categories = st.sidebar.multiselect("Product category",
                                        sorted(items["category"].unique()))

    orders = orders[(dates >= start) & (dates <= end)]
    if statuses:
        orders = orders[orders["order_status"].isin(statuses)]
    if states:
        ids = customers.loc[customers["customer_state"].isin(states), "customer_id"]
        orders = orders[orders["customer_id"].isin(ids)]
    if methods:
        payments = payments[payments["payment_type"].isin(methods)]
        orders = orders[orders["order_id"].isin(payments["order_id"])]
    if categories:
        items = items[items["category"].isin(categories)]
        orders = orders[orders["order_id"].isin(items["order_id"])]
    # isin (not merge) keeps one row per record, so totals are not doubled
    items = items[items["order_id"].isin(orders["order_id"])]
    payments = payments[payments["order_id"].isin(orders["order_id"])]
    customers = customers[customers["customer_id"].isin(orders["customer_id"])]
    return orders, items, payments, customers


def delivered_with_reviews(orders, reviews):
    """One row per delivered order: delay, status and mean review score."""
    done = orders[orders["order_status"] == "delivered"].copy()
    done["delay_days"] = calculate_delivery_delay(
        done["order_delivered_customer_date"], done["order_estimated_delivery_date"])
    done["delivery_status"] = classify_delivery_status(done["delay_days"])
    scores = reviews.groupby("order_id", as_index=False)["review_score"].mean()
    return done.merge(scores, on="order_id", how="left")


def category_table(items):
    return (items.groupby("category", as_index=False)
            .agg(total_items=("order_id", "size"), total_orders=("order_id", "nunique"),
                 total_sales=("price", "sum"))
            .sort_values("total_sales", ascending=False))


def monthly_table(orders, items):
    """Monthly product sales of delivered orders."""
    merged = orders[orders["order_status"] == "delivered"].merge(
        items[["order_id", "price"]], on="order_id")
    merged["month"] = merged["order_purchase_timestamp"].dt.strftime("%Y-%m")
    return merged.groupby("month", as_index=False).agg(
        total_orders=("order_id", "nunique"), total_sales=("price", "sum"))


@st.cache_data
def quality_report():
    return get_data_quality_report(get_data())


@st.cache_data
def run_sql(name, *args):
    """Run one of the sql_manager queries once and remember the result."""
    return getattr(db, name)(*args)


# ---------- Pages ----------
def eda(orders, items, data):
    banner("Data exploration", "Shape, types, statistics, outliers and correlation (filtered)")
    frame = items[["order_id", "price", "freight_value"]].merge(
        delivered_with_reviews(orders, data["order_reviews"])
        [["order_id", "delay_days", "review_score"]], on="order_id")
    numbers = frame.drop(columns="order_id")
    if numbers.empty:
        st.info("No delivered orders for these filters.")
        return
    a, b = st.columns(2)
    a.metric("Rows", f"{len(numbers):,}")
    b.metric("Numeric columns", numbers.shape[1])
    st.subheader("Descriptive statistics")
    st.dataframe(numbers.describe().round(2))
    st.subheader("Data types and missing values")
    table(pd.DataFrame({"column": numbers.columns, "type": numbers.dtypes.astype(str),
                        "missing_%": (numbers.isna().mean() * 100).round(2)}))
    st.subheader("Outliers (IQR method)")
    rows = []
    for column in numbers.columns:
        q1, q3 = np.nanpercentile(numbers[column], [25, 75])
        low, high = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        outside = (numbers[column] < low) | (numbers[column] > high)
        rows.append({"column": column, "outliers": int(outside.sum())})
    table(pd.DataFrame(rows))
    st.caption("Outliers are kept, because expensive items and long delays can be real.")
    show(viz.plot_correlation, numbers)
    
    st.subheader("Matrix operations (NumPy)")
    matrix = numbers.dropna().to_numpy(dtype=float)
    if len(matrix) > 1:
        std = matrix.std(axis=0, ddof=1)
        std[std == 0] = 1
        z = (matrix - matrix.mean(axis=0)) / std
        corr = z.T @ z / (len(z) - 1)
        st.dataframe(pd.DataFrame(corr, index=numbers.columns,
                                  columns=numbers.columns).round(2))
    if st.checkbox("Show missing values of all raw tables"):
        table(quality_report())


# (other pages)
def overview(data, orders, items, payments, customers):
    banner("Overview", "Key figures for the filtered orders")
    reviews = data["order_reviews"]
    reviews = reviews[reviews["order_id"].isin(orders["order_id"])]
    score = reviews["review_score"].mean()
    cards = [
        ("Total orders", f"{len(orders):,}"),
        ("Unique customers", f"{customers['customer_unique_id'].nunique():,}"),
        ("Delivered orders", f"{(orders['order_status'] == 'delivered').sum():,}"),
        ("Product sales", f"R$ {items['price'].sum():,.0f}"),
        ("Payment value", f"R$ {payments['payment_value'].sum():,.0f}"),
        ("Average review", "No reviews" if np.isnan(score) else f"{score:.2f} / 5"),
    ]
    columns = st.columns(3)
    for number, (label, value) in enumerate(cards):
        columns[number % 3].metric(label, value)
    st.caption("Product sales are item prices without freight. Payment value is what "
               "customers paid for these orders, including freight. With a category "
               "filter it still covers each whole order.")
    if not items.empty:
        by_category = category_table(items)
        st.info(f"Best selling category: **{by_category.iloc[0]['category']}**. "
                f"Most orders come from state **{customers['customer_state'].mode()[0]}**.")
        show(viz.plot_monthly_sales, monthly_table(orders, items))
        left, right = st.columns(2)
        with left:
            show(viz.plot_order_status, orders)
            show(viz.plot_review_scores, reviews)
        with right:
            show(viz.plot_sales_by_category, by_category.head(10))


def sales(orders, items, payments):
    banner("Sales", "Categories, monthly trend and payment methods (filtered)")
    top = st.slider("Number of categories to show", 5, 25, 10)
    by_category, monthly = category_table(items), monthly_table(orders, items)
    show(viz.plot_monthly_sales, monthly)
    left, right = st.columns(2)
    with left:
        show(viz.plot_sales_by_category, by_category.head(top))
    with right:
        show(viz.plot_payment_types, payments)
    show(viz.plot_price_distribution, items)
    with st.expander("Category and monthly tables"):
        table(by_category)
        table(monthly)


def customer_page(orders, items, customers):
    banner("Customers", "RFM segments and location (filtered)")
    if not (orders["order_status"] == "delivered").any():
        st.info("RFM needs delivered orders. Change the filters.")
        return
    rfm = get_rfm(orders, items, customers)
    summary = (rfm.groupby("Segment", as_index=False)
               .agg(customers=("customer_unique_id", "count"),
                    revenue=("Monetary", "sum"))
               .sort_values("revenue", ascending=False))
    summary["revenue_share_%"] = (summary["revenue"] / summary["revenue"].sum() * 100).round(1)
    left, right = st.columns(2)
    with left:
        st.subheader("RFM segments")
        table(summary)
        st.bar_chart(summary, x="Segment", y="customers")
    with right:
        show(viz.plot_orders_by_state, customers)
    st.subheader("Top 20 customers by spending")
    table(rfm.nlargest(20, "Monetary"))


def delivery(data, orders):
    banner("Delivery", "Early, on-time and late orders, and their review scores")
    done = delivered_with_reviews(orders, data["order_reviews"])
    known = done[done["delivery_status"] != "Unknown"]
    if known.empty:
        st.info("No delivered orders with dates for these filters.")
        return
    a, b, c = st.columns(3)
    a.metric("Delivered orders", f"{len(done):,}")
    b.metric("Late rate", f"{np.mean(known['delivery_status'] == 'Delayed'):.1%}")
    c.metric("Average days vs estimate", f"{known['delay_days'].mean():.1f}")
    st.caption("A negative number means the order arrived before the estimated date.")
    left, right = st.columns(2)
    with left:
        show(viz.plot_delivery_performance, orders)
    with right:
        show(viz.plot_review_by_delivery, known)
    table(known.groupby("delivery_status", as_index=False)
          .agg(orders=("order_id", "count"), average_review=("review_score", "mean")))
    st.caption("This shows an association. It does not prove that delay causes low scores.")


def sql_page():
    banner("SQL results", "Queries on the complete database. Sidebar filters do not apply.")
    one, two, three, four = st.tabs(["Categories", "Monthly", "Top customers",
                                     "Spending segments"])
    with one:
        table(run_sql("get_sales_by_category", 15))
    with two:
        table(run_sql("get_monthly_sales_trend"))
    with three:
        table(run_sql("get_top_customers", 20))
    with four:
        segments = run_sql("get_customer_spending_segments")
        show(viz.plot_customer_spending_segments, segments)
        table(segments)
        st.caption("Fixed spending limits in SQL. These are not the RFM segments.")


def account_page(user):
    banner("Account", "Create, read, update and delete user records")
    st.subheader("Registered users")
    table(db.execute_query("SELECT username, created_at FROM users ORDER BY username"))
    st.caption("New users are created on the Create account tab of the sign-in page.")
    with st.form("rename"):
        new_name = st.text_input("Change my username", user["name"]).strip()
        if st.form_submit_button("Save username"):
            try:
                db.update_username(user["id"], new_name)
                db.log_user_action(user["id"], "rename", new_name)
                user["name"] = new_name
                st.rerun()
            except ValueError as error:
                st.error(str(error))
            except sqlite3.IntegrityError:
                st.error("This username is taken.")
    with st.form("delete"):
        sure = st.checkbox("I want to delete my account permanently")
        if st.form_submit_button("Delete account"):
            if sure:
                db.delete_user(user["id"])
                st.session_state.clear()
                st.rerun()
            st.error("Tick the box first.")


def activity_page(user):
    banner("Activity log", "Your own actions, newest first (times are UTC)")
    log = db.get_user_actions(user["id"], 500)
    chosen = st.multiselect("Filter by action", sorted(log["action"].unique()))
    if chosen:
        log = log[log["action"].isin(chosen)]
    table(log[["username", "action", "details", "action_timestamp"]])


def main():
    try:
        setup()
    except FileNotFoundError as error:
        st.error(f"{error}. Put the Kaggle CSV files in data/raw and reload.")
        st.stop()
    user = st.session_state.get("user")
    if not user:
        login_page()
        return
    st.sidebar.title("📦 Olist Analytics")
    page = st.sidebar.radio("Page", ["Overview", "Data exploration", "Sales", "Customers", "Delivery",
                                     "SQL results", "Account", "Activity log"])
    st.sidebar.write(f"Signed in as **{user['name']}**")
    if st.sidebar.button("Sign out"):
        db.log_user_action(user["id"], "logout")
        st.session_state.clear()
        st.rerun()
    # Log a page view only when the page changes, not on every rerun
    if st.session_state.get("last_page") != page:
        db.log_user_action(user["id"], "view_page", page)
        st.session_state.last_page = page

    if page == "SQL results":
        sql_page()
    elif page == "Account":
        account_page(user)
    elif page == "Activity log":
        activity_page(user)
    else:
        data = get_data()
        orders, items, payments, customers = sidebar_filters(data)
        if orders.empty:
            st.warning("No orders match these filters.")
        elif page == "Overview":
            overview(data, orders, items, payments, customers)
        elif page == "Data exploration":
            eda(orders, items, data)
        elif page == "Sales":
            sales(orders, items, payments)
        elif page == "Customers":
            customer_page(orders, items, customers)
        else:
            delivery(data, orders)


main()
