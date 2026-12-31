# E-Commerce Customer Segmentation and Delivery Performance Analysis

**Student:** Yaren Suludag (499872)
**Type:** University final individual project
**Live app:** https://yaren-olist-ecommerce-analytics.streamlit.app/

**Source code:** https://github.com/yarenSuludag/olist-ecommerce-analytics

To try the app, open **Create account**, choose a username and a password (8+ characters), then sign in.

## 1. Dataset
Brazilian E-Commerce Public Dataset by Olist, from Kaggle:
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

The data is not included in the submission. Download it and copy these files into `data/raw/`:

| File | Content |
|---|---|
| olist_orders_dataset.csv | Order status and dates |
| olist_customers_dataset.csv | Customer IDs and location |
| olist_order_items_dataset.csv | Products, price and freight per order |
| olist_order_payments_dataset.csv | Payment type and value |
| olist_order_reviews_dataset.csv | Review scores and comments |
| olist_products_dataset.csv | Product category and measurements |
| product_category_name_translation.csv | Portuguese to English category names |

## 2. Business problem
An e-commerce company wants to know which customers are valuable, how often orders are late,
and how delivery relates to customer satisfaction.

Research questions:
1. How can customers be segmented by purchasing behaviour?
2. How often are orders delivered early, on time or late?
3. Is delivery performance related to review score?
4. What patterns appear in sales, product categories and payment types?
5. Which customer groups contribute most to revenue?

## 3. How to run
Requires Python 3. Run all commands in the project folder.

Windows (PowerShell):
```
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m scripts.setup_database
.\.venv\Scripts\python -m streamlit run app.py
```

macOS or Linux:
```
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m scripts.setup_database
./.venv/bin/python -m streamlit run app.py
```

`setup_database` creates `olist.db`. The app also does this on its first start.
On first use, open **Create account** (password of at least 8 characters), then sign in.
Optional check of table row counts (after creating the database):
`.\.venv\Scripts\python check_database.py`

## 4. Recommended reading order and files
| Order | File | What it does |
|---|---|---|
| 1 | scripts/data_loader.py | Reads the CSV files, trims text, removes exact duplicates, converts dates, reports missing values |
| 2 | scripts/custom_logic.py | Delivery delay and status; RFM scores and segments using loops and if/elif/else |
| 3 | scripts/sql_manager.py | SQLite connection, tables, analysis queries, users and activity log |
| 4 | scripts/setup_database.py | Loads the cleaned data into SQLite |
| 5 | scripts/visualizations.py | Ten Matplotlib and Seaborn charts |
| 6 | app.py | Streamlit interface that connects the modules |
| - | check_database.py | Prints row counts of the database tables |
| - | requirements.txt | Required Python packages |
| - | scripts/__init__.py | Marks `scripts` as a Python package |

## 5. Data preparation
- Missing delivery dates are kept: the order may not have been delivered.
- Reviews without comments are kept, because the score is still useful.
- Missing product measurements are not replaced with zero.
- Missing categories are shown as `Unknown`.
- Outliers are counted with the IQR method but not removed.

## 6. Business rules
**Delivery status** (actual date compared with estimated date): Early, On Time (same day),
Delayed, or Unknown (a date is missing).

**RFM segments** (delivered orders only). Recency, Frequency and Monetary each get a score
from 1 to 5 by rank. The sum gives the segment:

| Total score | Segment |
|---|---|
| 13 or more | Champions |
| 10 to 12 | Loyal Customers |
| 7 to 9 | Potential Customers |
| 5 to 6 | At Risk |
| below 5 | Needs Attention |

Limitation: most customers ordered only once, so their frequency ranks are tied.

**SQL spending segments** (a separate method): Low below 100, Medium below 500,
High below 1000, Premium 1000 or more (BRL).

## 7. SQL
Dataset tables: `orders`, `customers`, `order_items`, `order_payments`, `order_reviews`,
`products`, `category_translation`. Application tables: `users`, `user_actions`.

The queries use INNER JOIN, LEFT JOIN, GROUP BY, HAVING, ORDER BY, CASE and CTEs (`WITH`).
User input is passed with `?` parameters. Passwords are stored as salted PBKDF2-SHA256 hashes.

## 8. Dashboard pages
| Page | Content |
|---|---|
| Overview | KPI cards, monthly sales, categories, review scores |
| Data exploration | Statistics, data types, missing values, outliers, correlation heatmap |
| Sales | Category slider, monthly trend, payment types, price histogram |
| Customers | RFM segments, orders by state, top customers |
| Delivery | Late rate, delivery status, review score by status |
| SQL results | Query results for the complete database |
| Account | List users; rename or delete your own account |
| Activity log | Your own recorded actions |

Sidebar filters (purchase date, order status, state, payment type, category) apply to the
analysis pages, not to SQL results. Product sales exclude freight; payment value includes it.

## 9. Visualizations
Payment type donut, review score bars, category sales bars, monthly sales line and bars,
spending segment bars, orders by state bars, delivery status bars, review score box plot,
price histogram and correlation heatmap.

## 10. Limitations
- The relation between delivery and review score is an association, not proof of causation.
- On a free cloud service, accounts and logs in SQLite can be lost when the app restarts.
