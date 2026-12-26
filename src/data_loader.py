"""
Zara Intelligence — MySQL Data Loader
======================================
Loads all CSV files from data/raw/ into the zara_intelligence MySQL database.
Also generates and loads the dim_date table (not a CSV — built in Python).

Usage:
    python src/data_loader.py

Prerequisites:
    1. MySQL 8.0 running locally
    2. Database created:  mysql -u root -p < database/01_create_database.sql
    3. Tables created:    mysql -u root -p zara_intelligence < database/02_create_tables.sql
    4. Set credentials below or in a .env file

Configuration:
    Edit DB_CONFIG below or set environment variables:
        MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD
"""

import os
import sys
import math
import pandas as pd
import numpy as np
from datetime import date, timedelta
import mysql.connector
from mysql.connector import Error
from tqdm import tqdm

# ─────────────────────────────────────────────
# DATABASE CONFIGURATION
# ─────────────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("MYSQL_HOST",     "localhost"),
    "port":     int(os.getenv("MYSQL_PORT", "3306")),
    "user":     os.getenv("MYSQL_USER",     "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),   # ← set via environment variable
    "database": "zara_intelligence",
    "auth_plugin": "mysql_native_password",
    "allow_local_infile": True,
}

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
BATCH_SIZE = 2000   # rows per INSERT batch


# ─────────────────────────────────────────────
# CONNECTION HELPER
# ─────────────────────────────────────────────

def get_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        if conn.is_connected():
            return conn
    except Error as e:
        print(f"\n  ✗ MySQL connection failed: {e}")
        print("  Ensure MySQL is running and credentials are correct in src/data_loader.py")
        sys.exit(1)


# ─────────────────────────────────────────────
# GENERIC BATCH LOADER
# ─────────────────────────────────────────────

def load_table(conn, table_name: str, df: pd.DataFrame, truncate: bool = True):
    """
    Loads a DataFrame into a MySQL table using batched INSERT statements.
    Uses executemany for performance; respects foreign key order.
    """
    cursor = conn.cursor()

    if truncate:
        cursor.execute(f"SET FOREIGN_KEY_CHECKS = 0")
        cursor.execute(f"TRUNCATE TABLE {table_name}")
        cursor.execute(f"SET FOREIGN_KEY_CHECKS = 1")

    # Replace NaN/NaT with None for MySQL NULL handling
    df = df.where(pd.notnull(df), None)

    cols     = list(df.columns)
    placeholders = ", ".join(["%s"] * len(cols))
    col_list = ", ".join([f"`{c}`" for c in cols])
    sql = f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})"

    # Convert to list of tuples
    records = [tuple(row) for row in df.itertuples(index=False, name=None)]
    n_batches = math.ceil(len(records) / BATCH_SIZE)

    for i in tqdm(range(n_batches), desc=f"  Loading {table_name}", leave=False):
        batch = records[i * BATCH_SIZE : (i + 1) * BATCH_SIZE]
        cursor.executemany(sql, batch)

    conn.commit()
    cursor.close()

    # Verify
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    cursor.close()
    print(f"  ✓ {table_name:<22} {count:>10,} rows loaded")
    return count


# ─────────────────────────────────────────────
# DIM_DATE BUILDER
# ─────────────────────────────────────────────

INDIAN_EVENTS = [
    # (year, month, day_start, day_end, label)
    (2022, 1,  1,  20, "End-of-Season Sale"),
    (2022, 2, 10,  15, "Valentine's Day"),
    (2022, 3, 15,  25, "Spring Collection"),
    (2022, 4, 28,   5, "Eid"),          # wraps into May
    (2022, 6, 20,  30, "Back to School"),
    (2022, 7, 10,  25, "End-of-Season Sale"),
    (2022, 9, 25,  30, "Navratri"),
    (2022,10,  1,  15, "Navratri"),
    (2022,10, 15,  31, "Diwali Festive"),
    (2022,11,  1,  15, "Diwali Festive"),
    (2022,12, 20,  31, "Christmas-New Year"),
    (2023, 1,  1,  20, "End-of-Season Sale"),
    (2023, 2, 10,  15, "Valentine's Day"),
    (2023, 3,  5,  10, "Holi Flash Sale"),
    (2023, 4, 20,  28, "Eid"),
    (2023, 6, 20,  30, "Back to School"),
    (2023, 7, 10,  28, "End-of-Season Sale"),
    (2023,10, 15,  24, "Navratri"),
    (2023,11, 10,  20, "Diwali Festive"),
    (2023,12, 20,  31, "Christmas-New Year"),
    (2024, 1,  1,  22, "End-of-Season Sale"),
    (2024, 2, 10,  15, "Valentine's Day"),
    (2024, 3, 10,  20, "Spring Collection"),
    (2024, 4,  8,  16, "Eid"),
    (2024, 6, 20,  30, "Back to School"),
    (2024, 7, 10,  28, "End-of-Season Sale"),
    (2024,10,  2,  12, "Navratri"),
    (2024,10, 25,  31, "Diwali Festive"),
    (2024,11,  1,  10, "Diwali Festive"),
    (2024,12, 20,  31, "Christmas-New Year"),
]

def build_dim_date() -> pd.DataFrame:
    rows = []
    start = date(2022, 1, 1)
    end   = date(2024, 12, 31)

    # Build event lookup set
    event_map = {}
    for yr, mo, ds, de, lbl in INDIAN_EVENTS:
        d = date(yr, mo, ds)
        while d.month == mo and d <= end:
            if d.year == yr:
                event_map[d] = lbl
            d += timedelta(days=1)
            if de < ds and d.month != mo:  # wraps to next month
                d2 = date(yr, mo + 1 if mo < 12 else 1, 1)
                while d2.day <= de:
                    event_map[d2] = lbl
                    d2 += timedelta(days=1)
                break

    season_map = {
        1:"Winter", 2:"Winter", 3:"Spring",
        4:"Spring", 5:"Summer", 6:"Monsoon",
        7:"Monsoon", 8:"Monsoon", 9:"Autumn",
        10:"Autumn",11:"Winter",12:"Winter"
    }

    day_names = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]

    current = start
    while current <= end:
        dow  = current.weekday()
        rows.append({
            "date_id":          current,
            "day_of_week":      day_names[dow],
            "day_num":          dow,
            "week_num":         current.isocalendar()[1],
            "month_num":        current.month,
            "month_name":       current.strftime("%B"),
            "quarter":          (current.month - 1) // 3 + 1,
            "year":             current.year,
            "is_weekend":       int(dow >= 5),
            "is_festive_period": int(current in event_map),
            "season_label":     season_map[current.month],
            "indian_event":     event_map.get(current, None),
        })
        current += timedelta(days=1)

    df = pd.DataFrame(rows)
    df["date_id"] = pd.to_datetime(df["date_id"]).dt.date
    return df


# ─────────────────────────────────────────────
# CSV PREP HELPERS
# ─────────────────────────────────────────────

def prep_categories(df):
    return df[["category_id","category_name","subcategory_id","subcategory_name",
               "category_code","subcategory_code","season_relevance"]]

def prep_products(df):
    df = df.copy()
    df["launch_date"] = pd.to_datetime(df["launch_date"]).dt.date
    df["is_high_return"]    = df["is_high_return"].astype(int)
    df["is_stockout_prone"] = df["is_stockout_prone"].astype(int)
    return df[["product_id","product_name","category_id","subcategory_id",
               "category_name","subcategory_name","retail_price_inr","cost_price_inr",
               "gross_margin_pct","season","product_status","launch_date",
               "colours_available","sizes_available","is_high_return",
               "is_stockout_prone","demand_base"]]

def prep_stores(df):
    df = df.copy()
    df["opening_date"] = pd.to_datetime(df["opening_date"]).dt.date
    df["is_simulated"] = 1
    return df[["store_id","store_name","city","state","city_tier","store_type",
               "store_size","area_sqft","opening_date","is_simulated",
               "revenue_weight","latitude","longitude"]]

def prep_customers(df):
    df = df.copy()
    df["registration_date"] = pd.to_datetime(df["registration_date"]).dt.date
    return df[["customer_id","full_name","gender","age","city","state","tier",
               "email","phone","registration_date","channel_preference",
               "customer_segment","membership_tier"]]

def prep_discounts(df):
    df = df.copy()
    df["start_date"] = pd.to_datetime(df["start_date"]).dt.date
    df["end_date"]   = pd.to_datetime(df["end_date"]).dt.date
    return df[["discount_id","campaign_name","discount_type","discount_pct",
               "start_date","end_date","applicable_category","min_purchase_inr"]]

def prep_orders(df):
    df = df.copy()
    df["order_date"]    = pd.to_datetime(df["order_date"]).dt.date
    df["delivery_date"] = pd.to_datetime(df["delivery_date"], errors="coerce").dt.date
    return df[["order_id","customer_id","store_id","order_date","channel",
               "payment_method","order_status","subtotal_inr","discount_amount_inr",
               "final_amount_inr","delivery_date"]]

def prep_items(df):
    df = df.copy()
    df["discount_id"] = df["discount_id"].where(df["discount_id"].notna(), None)
    return df[["order_item_id","order_id","product_id","quantity","unit_price_inr",
               "discount_id","discount_pct","discounted_price_inr","line_total_inr",
               "cost_price_inr","gross_profit_inr","colour","size"]]

def prep_returns(df):
    df = df.copy()
    df["return_date"] = pd.to_datetime(df["return_date"]).dt.date
    return df[["return_id","order_item_id","order_id","product_id","customer_id",
               "return_date","return_reason","return_resolution",
               "refund_amount_inr","quantity_returned"]]

def prep_inventory(df):
    df = df.copy()
    df["snapshot_date"] = pd.to_datetime(df["snapshot_date"]).dt.date
    df["is_stockout"]   = df["is_stockout"].astype(int)
    return df[["inventory_id","product_id","store_id","snapshot_date",
               "opening_stock","units_sold","units_restocked","closing_stock",
               "is_stockout","weeks_of_supply"]]


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    print("\n" + "="*55)
    print("  ZARA INTELLIGENCE — MySQL Data Loader")
    print("="*55)

    conn = get_connection()
    print(f"\n  Connected to MySQL {conn.get_server_info()} @ {DB_CONFIG['host']}")

    # Disable FK checks during bulk load, re-enable after
    cursor = conn.cursor()
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    cursor.execute("SET SESSION wait_timeout = 28800")
    cursor.execute("SET SESSION net_read_timeout = 3600")
    cursor.close()

    total_rows = 0

    # ── 1. dim_date (generated, not from CSV) ──
    print("\n  Building dim_date...")
    date_df = build_dim_date()
    n = load_table(conn, "dim_date", date_df)
    total_rows += n

    # ── 2. dim_categories ──
    print()
    df = prep_categories(pd.read_csv(os.path.join(RAW_DIR, "categories.csv")))
    n = load_table(conn, "dim_categories", df)
    total_rows += n

    # ── 3. dim_products ──
    df = prep_products(pd.read_csv(os.path.join(RAW_DIR, "products.csv")))
    n = load_table(conn, "dim_products", df)
    total_rows += n

    # ── 4. dim_stores ──
    df = prep_stores(pd.read_csv(os.path.join(RAW_DIR, "stores.csv")))
    n = load_table(conn, "dim_stores", df)
    total_rows += n

    # ── 5. dim_customers ──
    df = prep_customers(pd.read_csv(os.path.join(RAW_DIR, "customers.csv")))
    n = load_table(conn, "dim_customers", df)
    total_rows += n

    # ── 6. dim_discounts ──
    df = prep_discounts(pd.read_csv(os.path.join(RAW_DIR, "discounts.csv")))
    n = load_table(conn, "dim_discounts", df)
    total_rows += n

    # ── 7. fact_orders ──
    df = prep_orders(pd.read_csv(os.path.join(RAW_DIR, "orders.csv")))
    n = load_table(conn, "fact_orders", df)
    total_rows += n

    # ── 8. fact_order_items ──
    print("  (Loading 105k rows — may take ~30s)")
    df = prep_items(pd.read_csv(os.path.join(RAW_DIR, "order_items.csv")))
    n = load_table(conn, "fact_order_items", df)
    total_rows += n

    # ── 9. fact_returns ──
    df = prep_returns(pd.read_csv(os.path.join(RAW_DIR, "returns.csv")))
    n = load_table(conn, "fact_returns", df)
    total_rows += n

    # ── 10. fact_inventory (1.96M rows) ──
    print("  (Loading 1.96M inventory rows — may take 2-4 mins)")
    df = prep_inventory(pd.read_csv(os.path.join(RAW_DIR, "inventory.csv")))
    n = load_table(conn, "fact_inventory", df)
    total_rows += n

    # Re-enable FK checks
    cursor = conn.cursor()
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    cursor.close()
    conn.commit()

    # ── Summary ──
    print(f"\n{'='*55}")
    print(f"  LOAD COMPLETE — {total_rows:,} total rows inserted")
    print(f"{'='*55}")

    # Quick row count verification
    print("\n  Row count verification:")
    tables = ["dim_date","dim_categories","dim_products","dim_stores",
              "dim_customers","dim_discounts","fact_orders",
              "fact_order_items","fact_returns","fact_inventory"]
    cursor = conn.cursor()
    for t in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {t}")
        cnt = cursor.fetchone()[0]
        print(f"    {t:<25} {cnt:>12,}")
    cursor.close()
    conn.close()
    print()


if __name__ == "__main__":
    main()
