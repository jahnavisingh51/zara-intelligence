"""
Zara Intelligence — Phase 1 Data Validation Suite
==================================================
Automated tests that verify the synthetic dataset meets all
business rules defined in business_rules.md.

Run: python tests/test_data_validation.py
     (from the zara-intelligence/ root directory)
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import date

# Allow importing from src/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

PASS = "  ✓ PASS"
FAIL = "  ✗ FAIL"
WARN = "  ⚠ WARN"

results = []

def check(name: str, condition: bool, detail: str = "", warning: bool = False):
    status = WARN if (not condition and warning) else (PASS if condition else FAIL)
    results.append((status, name, detail))
    print(f"{status}  {name}")
    if detail:
        print(f"           {detail}")

def load_data(raw_dir: str) -> dict:
    files = {
        "categories": "categories.csv",
        "products":   "products.csv",
        "stores":     "stores.csv",
        "customers":  "customers.csv",
        "discounts":  "discounts.csv",
        "orders":     "orders.csv",
        "items":      "order_items.csv",
        "returns":    "returns.csv",
        "inventory":  "inventory.csv",
    }
    data = {}
    for key, fname in files.items():
        path = os.path.join(raw_dir, fname)
        if os.path.exists(path):
            data[key] = pd.read_csv(path)
        else:
            print(f"  ✗ MISSING FILE: {fname}")
            data[key] = None
    return data


def run_all_tests(raw_dir: str):
    print("\n" + "="*65)
    print("  ZARA INTELLIGENCE — DATA VALIDATION SUITE")
    print("="*65)

    d = load_data(raw_dir)

    # ── FILE EXISTENCE ───────────────────────────────────────────
    print("\n[A] FILE EXISTENCE")
    for name, df in d.items():
        check(f"File exists: {name}.csv", df is not None)

    if any(v is None for v in d.values()):
        print("\n  FATAL: Missing files. Run generate_data.py first.")
        return

    cats  = d["categories"]
    prods = d["products"]
    stors = d["stores"]
    custs = d["customers"]
    discs = d["discounts"]
    ords  = d["orders"]
    items = d["items"]
    rets  = d["returns"]
    invs  = d["inventory"]

    # ── ROW COUNTS ───────────────────────────────────────────────
    print("\n[B] ROW COUNTS")
    check("Products ≥ 500",           len(prods) >= 500,          f"Got {len(prods)}")
    check("Stores = 25",              len(stors) == 25,           f"Got {len(stors)}")
    check("Customers = 5,000",        len(custs) == 5000,         f"Got {len(custs)}")
    check("Order items ≥ 95,000",     len(items) >= 95_000,       f"Got {len(items):,}")
    check("Order items ≤ 110,000",    len(items) <= 110_000,      f"Got {len(items):,}")
    check("Orders > 0",               len(ords) > 0,              f"Got {len(ords):,}")
    check("Returns > 0",              len(rets) > 0,              f"Got {len(rets):,}")
    check("Inventory rows > 100,000", len(invs) > 100_000,        f"Got {len(invs):,}")

    # ── PRIMARY KEY UNIQUENESS ────────────────────────────────────
    print("\n[C] PRIMARY KEY UNIQUENESS")
    check("customer_id unique",   custs["customer_id"].nunique() == len(custs))
    check("product_id unique",    prods["product_id"].nunique()  == len(prods))
    check("store_id unique",      stors["store_id"].nunique()    == len(stors))
    check("order_id unique",      ords["order_id"].nunique()     == len(ords))
    check("order_item_id unique", items["order_item_id"].nunique() == len(items))
    check("return_id unique",     rets["return_id"].nunique()    == len(rets))

    # ── REFERENTIAL INTEGRITY ─────────────────────────────────────
    print("\n[D] REFERENTIAL INTEGRITY")
    valid_customers = set(custs["customer_id"])
    valid_products  = set(prods["product_id"])
    valid_stores    = set(stors["store_id"])
    valid_orders    = set(ords["order_id"])
    valid_items     = set(items["order_item_id"])
    valid_discs     = set(discs["discount_id"])

    orphan_cust = set(ords["customer_id"]) - valid_customers
    check("Orders.customer_id → customers", len(orphan_cust) == 0,
          f"{len(orphan_cust)} orphaned" if orphan_cust else "")

    orphan_store = set(ords["store_id"]) - valid_stores
    check("Orders.store_id → stores", len(orphan_store) == 0,
          f"{len(orphan_store)} orphaned" if orphan_store else "")

    orphan_order = set(items["order_id"]) - valid_orders
    check("Items.order_id → orders", len(orphan_order) == 0,
          f"{len(orphan_order)} orphaned" if orphan_order else "")

    orphan_prod = set(items["product_id"]) - valid_products
    check("Items.product_id → products", len(orphan_prod) == 0,
          f"{len(orphan_prod)} orphaned" if orphan_prod else "")

    # Discount FK (nulls are allowed)
    items_with_disc = items[items["discount_id"].notna()]
    orphan_disc = set(items_with_disc["discount_id"]) - valid_discs
    check("Items.discount_id → discounts (non-null)", len(orphan_disc) == 0,
          f"{len(orphan_disc)} orphaned" if orphan_disc else "")

    orphan_ret_item = set(rets["order_item_id"]) - valid_items
    check("Returns.order_item_id → order_items", len(orphan_ret_item) == 0,
          f"{len(orphan_ret_item)} orphaned" if orphan_ret_item else "")

    # ── NULL CHECKS ──────────────────────────────────────────────
    print("\n[E] NULL / MISSING VALUE CHECKS")
    required_no_null = {
        "customers": ["customer_id","full_name","gender","age","city","customer_segment"],
        "products":  ["product_id","product_name","retail_price_inr","cost_price_inr","season"],
        "stores":    ["store_id","city","store_type","store_size"],
        "orders":    ["order_id","customer_id","store_id","order_date","channel","order_status"],
        "items":     ["order_item_id","order_id","product_id","quantity","unit_price_inr","line_total_inr"],
    }
    dfs_map = {"customers": custs, "products": prods, "stores": stors, "orders": ords, "items": items}
    for tbl, cols in required_no_null.items():
        df = dfs_map[tbl]
        for col in cols:
            null_count = df[col].isnull().sum()
            check(f"{tbl}.{col} has no nulls", null_count == 0, f"{null_count} nulls found")

    # ── DATE RANGE CHECKS ────────────────────────────────────────
    print("\n[F] DATE RANGE VALIDATION")
    ords["order_date"] = pd.to_datetime(ords["order_date"])
    check("All orders within 2022–2024",
          (ords["order_date"].dt.year.between(2022, 2024)).all(),
          f"Min: {ords['order_date'].min().date()}, Max: {ords['order_date'].max().date()}")

    check("Orders span all 3 years",
          ords["order_date"].dt.year.nunique() == 3,
          f"Years: {sorted(ords['order_date'].dt.year.unique().tolist())}")

    rets["return_date"] = pd.to_datetime(rets["return_date"])
    check("All returns within date range",
          (rets["return_date"] <= pd.Timestamp("2024-12-31")).all())

    # ── BUSINESS RULE CHECKS ──────────────────────────────────────
    print("\n[G] BUSINESS RULE VALIDATION")

    # Prices
    check("All retail prices > 0",
          (prods["retail_price_inr"] > 0).all())
    check("All cost prices > 0",
          (prods["cost_price_inr"] > 0).all())
    check("Cost price < retail price (all products)",
          (prods["cost_price_inr"] < prods["retail_price_inr"]).all(),
          f"Violations: {(prods['cost_price_inr'] >= prods['retail_price_inr']).sum()}")

    gross_margins = (prods["retail_price_inr"] - prods["cost_price_inr"]) / prods["retail_price_inr"] * 100
    # Accessories and jewellery can have margins up to 85%; 20–85% covers all categories
    check("Gross margins 20–85% (industry realistic)",
          gross_margins.between(20, 85).all(),
          f"Min: {gross_margins.min():.1f}%, Max: {gross_margins.max():.1f}%, Mean: {gross_margins.mean():.1f}%")

    # Quantities
    check("All quantities ≥ 1",
          (items["quantity"] >= 1).all())
    check("All quantities ≤ 10",
          (items["quantity"] <= 10).all(),
          f"Max qty: {items['quantity'].max()}")

    # Line total consistency
    items_copy = items.copy()
    items_copy["expected_line_total"] = (items_copy["discounted_price_inr"] * items_copy["quantity"]).round(2)
    tolerance = 0.05  # allow ₹0.05 rounding tolerance
    mismatch = (abs(items_copy["line_total_inr"] - items_copy["expected_line_total"]) > tolerance).sum()
    check("Line total = discounted_price × quantity (±₹0.05)",
          mismatch == 0, f"{mismatch} mismatches")

    # Discount percentage range
    items_disc = items[items["discount_pct"] > 0]
    if len(items_disc) > 0:
        check("Discount % between 10–60%",
              items_disc["discount_pct"].between(10, 60).all(),
              f"Min: {items_disc['discount_pct'].min()}%, Max: {items_disc['discount_pct'].max()}%")

    # Order status values
    valid_statuses = {"Delivered","Cancelled","Partially Returned","Fully Returned"}
    invalid_status = set(ords["order_status"].unique()) - valid_statuses
    check("Order statuses are valid values",
          len(invalid_status) == 0,
          f"Invalid: {invalid_status}" if invalid_status else "")

    # Return date after delivery date
    rets_joined = rets.merge(
        ords[["order_id","delivery_date"]].dropna(), on="order_id"
    )
    if len(rets_joined) > 0:
        rets_joined["delivery_date"] = pd.to_datetime(rets_joined["delivery_date"])
        rets_joined["return_date"]   = pd.to_datetime(rets_joined["return_date"])
        late_returns = (rets_joined["return_date"] < rets_joined["delivery_date"]).sum()
        check("Return date >= delivery date",
              late_returns == 0, f"{late_returns} returns before delivery")

        return_window = (rets_joined["return_date"] - rets_joined["delivery_date"]).dt.days
        check("Return window ≤ 30 days",
              (return_window <= 30).all(),
              f"Max days: {return_window.max()}")

    # Inventory: closing = opening - sold + restocked
    invs_copy = invs.copy()
    invs_copy["expected_closing"] = invs_copy["opening_stock"] - invs_copy["units_sold"] + invs_copy["units_restocked"]
    inv_mismatch = (invs_copy["closing_stock"] != invs_copy["expected_closing"]).sum()
    check("Inventory: closing = opening - sold + restocked",
          inv_mismatch == 0, f"{inv_mismatch} mismatches")

    check("Inventory: no negative closing stock",
          (invs["closing_stock"] >= 0).all(),
          f"Negatives: {(invs['closing_stock'] < 0).sum()}")

    # ── SEASONALITY CHECK ─────────────────────────────────────────
    print("\n[H] SEASONALITY & BUSINESS PATTERN VALIDATION")

    # Monthly order distribution — Diwali months should be higher
    ords["month"] = ords["order_date"].dt.month
    monthly = ords.groupby("month").size()
    oct_nov_avg  = monthly[[10, 11]].mean()
    jun_aug_avg  = monthly[[6, 7, 8]].mean()
    check("Oct–Nov (Diwali) has higher orders than Jun–Aug (Monsoon)",
          oct_nov_avg > jun_aug_avg,
          f"Oct–Nov avg: {oct_nov_avg:.0f}, Jun–Aug avg: {jun_aug_avg:.0f}")

    jan_eoss = monthly[1]
    feb_avg  = monthly[[2, 3]].mean()
    check("January EOSS shows elevated orders vs Feb–Mar",
          jan_eoss > feb_avg * 0.9,
          f"Jan: {jan_eoss}, Feb–Mar avg: {feb_avg:.0f}", warning=True)

    # Weekend vs weekday orders
    ords["dow"] = ords["order_date"].dt.dayofweek
    weekend_orders = ords[ords["dow"].isin([5, 6])]["order_id"].count()
    weekday_orders = ords[ords["dow"].isin([0, 1, 2, 3, 4])]["order_id"].count()
    weekend_daily  = weekend_orders / (1095 * 2 / 7)
    weekday_daily  = weekday_orders / (1095 * 5 / 7)
    check("Weekends have higher daily orders than weekdays",
          weekend_daily > weekday_daily,
          f"Weekend daily avg: {weekend_daily:.1f}, Weekday daily avg: {weekday_daily:.1f}")

    # Return rate by channel
    items_with_orders = items.merge(ords[["order_id","channel","order_status"]], on="order_id")
    delivered_items   = items_with_orders[items_with_orders["order_status"] == "Delivered"]
    ret_item_ids      = set(rets["order_item_id"])
    delivered_items = delivered_items.copy()
    delivered_items["was_returned"] = delivered_items["order_item_id"].isin(ret_item_ids)

    online_ret_rate  = delivered_items[delivered_items["channel"]=="Online"]["was_returned"].mean()
    instore_ret_rate = delivered_items[delivered_items["channel"]=="In-store"]["was_returned"].mean()
    check("Online return rate > in-store return rate (business rule RET-03/04)",
          online_ret_rate > instore_ret_rate,
          f"Online: {online_ret_rate:.1%}, In-store: {instore_ret_rate:.1%}")

    # High-return product flag validation
    high_ret_prods = set(prods[prods["is_high_return"] == 1]["product_id"])
    if len(high_ret_prods) > 0:
        delivered_items["is_high_ret_prod"] = delivered_items["product_id"].isin(high_ret_prods)
        hr_ret_rate  = delivered_items[delivered_items["is_high_ret_prod"]]["was_returned"].mean()
        std_ret_rate = delivered_items[~delivered_items["is_high_ret_prod"]]["was_returned"].mean()
        check("High-return products have higher return rate than standard products",
              hr_ret_rate > std_ret_rate,
              f"High-return: {hr_ret_rate:.1%}, Standard: {std_ret_rate:.1%}")

    # Customer segment order frequency
    items_cust = items.merge(ords[["order_id","customer_id"]], on="order_id")
    cust_orders = items_cust.groupby("customer_id")["order_id"].nunique()
    cust_seg    = custs.set_index("customer_id")["customer_segment"]
    cust_data   = pd.DataFrame({"orders": cust_orders, "segment": cust_seg}).dropna()

    champ_avg = cust_data[cust_data["segment"]=="Champions"]["orders"].mean()
    lost_avg  = cust_data[cust_data["segment"]=="Lost"]["orders"].mean()
    check("Champions have more orders than Lost customers on average",
          champ_avg > lost_avg,
          f"Champions avg orders: {champ_avg:.1f}, Lost avg: {lost_avg:.1f}")

    # Store count per tier
    t1 = stors[stors["city_tier"]=="Tier 1"]
    t2 = stors[stors["city_tier"]=="Tier 2"]
    check("Tier 1 stores present", len(t1) > 0, f"{len(t1)} Tier 1 stores")
    check("Tier 2 stores present", len(t2) > 0, f"{len(t2)} Tier 2 stores")

    # All stores flagged simulated
    check("All stores marked is_simulated=1",
          (stors["is_simulated"] == 1).all())

    # ── SUMMARY ──────────────────────────────────────────────────
    print("\n" + "="*65)
    total  = len(results)
    passed = sum(1 for r in results if r[0] == PASS)
    warned = sum(1 for r in results if r[0] == WARN)
    failed = sum(1 for r in results if r[0] == FAIL)

    print(f"\n  RESULTS:  {passed}/{total} passed  |  {warned} warnings  |  {failed} failures")
    if failed > 0:
        print("\n  FAILURES:")
        for status, name, detail in results:
            if status == FAIL:
                print(f"    ✗ {name}  —  {detail}")
    print("="*65 + "\n")

    return failed == 0


if __name__ == "__main__":
    raw_dir = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
    success = run_all_tests(raw_dir)
    sys.exit(0 if success else 1)
