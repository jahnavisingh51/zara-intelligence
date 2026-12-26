"""
Zara Intelligence — Power BI Excel Export
==========================================
Exports all tables needed by Power BI into a single multi-sheet
Excel workbook: powerbi/ZaraIntelligence_Data.xlsx

Use this if the MySQL connector is not available in your Power BI Desktop.
Power BI can import directly from Excel via Get Data → Excel.

Run from project root:
    python src/export_for_powerbi.py
"""

import os, sys
import pandas as pd
import numpy as np
import mysql.connector
from mysql.connector import Error

RAW_DIR  = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
OUT_DIR  = os.path.join(os.path.dirname(__file__), "..", "powerbi")
os.makedirs(OUT_DIR, exist_ok=True)

DB_CONFIG = {
    "host":        "localhost",
    "port":        3306,
    "user":        "root",
    "password":    os.environ.get("MYSQL_PASSWORD", ""),
    "database":    "zara_intelligence",
    "auth_plugin": "mysql_native_password",
}


def get_conn():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        print(f"  MySQL unavailable ({e}) — loading from CSV instead")
        return None


def query_to_df(conn, sql: str) -> pd.DataFrame:
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    cur.close()
    return pd.DataFrame(rows, columns=cols)


def main():
    print("\n" + "="*55)
    print("  ZARA INTELLIGENCE — Power BI Excel Export")
    print("="*55)

    out_path = os.path.join(OUT_DIR, "ZaraIntelligence_Data.xlsx")
    conn = get_conn()

    sheets = {}

    if conn:
        print("\n  Loading from MySQL...")

        # Dimension tables
        for tbl in ["dim_date","dim_categories","dim_products",
                    "dim_stores","dim_customers","dim_discounts"]:
            sheets[tbl] = query_to_df(conn, f"SELECT * FROM {tbl}")
            print(f"  ✓ {tbl:<28} {len(sheets[tbl]):>8,} rows")

        # Fact tables (chunked for memory)
        for tbl in ["fact_orders","fact_order_items","fact_returns"]:
            sheets[tbl] = query_to_df(conn, f"SELECT * FROM {tbl}")
            print(f"  ✓ {tbl:<28} {len(sheets[tbl]):>8,} rows")

        # Analytical views
        for view in ["vw_monthly_revenue","vw_product_performance",
                     "vw_customer_summary","vw_store_performance"]:
            sheets[view] = query_to_df(conn, f"SELECT * FROM {view}")
            print(f"  ✓ {view:<28} {len(sheets[view]):>8,} rows")

        conn.close()
    else:
        print("\n  Loading from CSV files...")
        csv_map = {
            "dim_categories":   "categories.csv",
            "dim_products":     "products.csv",
            "dim_stores":       "stores.csv",
            "dim_customers":    "customers.csv",
            "dim_discounts":    "discounts.csv",
            "fact_orders":      "orders.csv",
            "fact_order_items": "order_items.csv",
            "fact_returns":     "returns.csv",
        }
        for sheet, fname in csv_map.items():
            path = os.path.join(RAW_DIR, fname)
            df = pd.read_csv(path)
            sheets[sheet] = df
            print(f"  ✓ {sheet:<28} {len(df):>8,} rows")

    # Always load from processed CSVs
    print("\n  Loading processed datasets...")
    proc_map = {
        "rfm_segments":        "segmentation_final.csv",
        "forecast_results":    "forecast_results.csv",
        "model_evaluation":    "model_evaluation.csv",
        "product_kpis":        "product_performance.csv",
    }
    for sheet, fname in proc_map.items():
        path = os.path.join(PROC_DIR, fname)
        if os.path.exists(path):
            df = pd.read_csv(path)
            sheets[sheet] = df
            print(f"  ✓ {sheet:<28} {len(df):>8,} rows")

    # Write to Excel
    print(f"\n  Writing to {os.path.basename(out_path)}...")
    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        for sheet_name, df in sheets.items():
            # Excel sheet names max 31 chars
            safe_name = sheet_name[:31]
            df.to_excel(writer, sheet_name=safe_name, index=False)
            print(f"  ✓ Sheet: {safe_name}")

    size_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"\n  ✓ Saved: powerbi/ZaraIntelligence_Data.xlsx  ({size_mb:.1f} MB)")
    print(f"  Sheets: {len(sheets)}")
    print("\n  Power BI import: Get Data → Excel → select this file")
    print("="*55)


if __name__ == "__main__":
    main()
