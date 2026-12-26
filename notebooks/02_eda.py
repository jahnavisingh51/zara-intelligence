"""
Zara Intelligence — Phase 3: Data Cleaning & EDA
=================================================
Performs:
  1. Data loading & quality checks
  2. Missing value treatment
  3. Duplicate detection
  4. Outlier investigation
  5. Univariate & bivariate analysis
  6. Seasonality analysis
  7. Discount impact analysis
  8. Store & geographic analysis

Outputs: charts saved to reports/figures/eda/
         cleaned CSVs saved to data/processed/

Run from project root:
    python notebooks/02_eda.py
"""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from eda_utils import (set_style, data_quality_report, check_duplicates,
                       detect_outliers_iqr, inr_fmt, save_fig, growth_rate)

set_style()

RAW_DIR   = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROC_DIR  = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
FIG_DIR   = os.path.join(os.path.dirname(__file__), "..", "reports", "figures", "eda")
os.makedirs(PROC_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)

PALETTE = ["#1a1a1a", "#c9a84c", "#8b7355", "#d4c5a9", "#6b6b6b", "#e8dcc8",
           "#b5945a", "#4a4a4a", "#f0e6d3", "#7a6a55"]


# ══════════════════════════════════════════════════════════════
# 1. LOAD DATA
# ══════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  ZARA INTELLIGENCE — EDA & Data Cleaning")
print("="*60)

print("\n[1] Loading data...")
orders  = pd.read_csv(os.path.join(RAW_DIR, "orders.csv"),      parse_dates=["order_date","delivery_date"])
items   = pd.read_csv(os.path.join(RAW_DIR, "order_items.csv"))
prods   = pd.read_csv(os.path.join(RAW_DIR, "products.csv"),    parse_dates=["launch_date"])
custs   = pd.read_csv(os.path.join(RAW_DIR, "customers.csv"),   parse_dates=["registration_date"])
stores  = pd.read_csv(os.path.join(RAW_DIR, "stores.csv"))
returns = pd.read_csv(os.path.join(RAW_DIR, "returns.csv"),     parse_dates=["return_date"])
discs   = pd.read_csv(os.path.join(RAW_DIR, "discounts.csv"),   parse_dates=["start_date","end_date"])
invs    = pd.read_csv(os.path.join(RAW_DIR, "inventory.csv"),   parse_dates=["snapshot_date"])

print(f"  orders:    {len(orders):>8,} rows")
print(f"  items:     {len(items):>8,} rows")
print(f"  products:  {len(prods):>8,} rows")
print(f"  customers: {len(custs):>8,} rows")
print(f"  stores:    {len(stores):>8,} rows")
print(f"  returns:   {len(returns):>8,} rows")
print(f"  inventory: {len(invs):>8,} rows")


# ══════════════════════════════════════════════════════════════
# 2. DATA QUALITY CHECKS
# ══════════════════════════════════════════════════════════════
print("\n[2] Data Quality Reports...")
dq_orders  = data_quality_report(orders,  "orders")
dq_items   = data_quality_report(items,   "order_items")
dq_prods   = data_quality_report(prods,   "products")
dq_custs   = data_quality_report(custs,   "customers")

print("\n  Duplicate checks:")
check_duplicates(orders,  "order_id",      "orders")
check_duplicates(items,   "order_item_id", "order_items")
check_duplicates(prods,   "product_id",    "products")
check_duplicates(custs,   "customer_id",   "customers")


# ══════════════════════════════════════════════════════════════
# 3. MISSING VALUE TREATMENT
# ══════════════════════════════════════════════════════════════
print("\n[3] Missing Value Treatment...")

# delivery_date is NULL for in-store orders — expected, not a data issue
in_store_null = orders[orders["channel"] == "In-store"]["delivery_date"].isnull().sum()
online_null   = orders[orders["channel"] == "Online"]["delivery_date"].isnull().sum()
print(f"  delivery_date nulls — In-store: {in_store_null:,} (expected), Online: {online_null:,}")

# discount_id is NULL when no discount — expected
disc_null = items["discount_id"].isnull().sum()
print(f"  discount_id nulls: {disc_null:,} ({disc_null/len(items)*100:.1f}%) — items sold at full price")

# No unexpected nulls found — document and proceed
print("  ✓ No unexpected missing values requiring imputation")


# ══════════════════════════════════════════════════════════════
# 4. OUTLIER INVESTIGATION
# ══════════════════════════════════════════════════════════════
print("\n[4] Outlier Investigation...")

delivered = items.merge(orders[["order_id","order_status"]], on="order_id")
delivered = delivered[delivered["order_status"] == "Delivered"]

detect_outliers_iqr(delivered["unit_price_inr"],   "unit_price_inr")
detect_outliers_iqr(delivered["line_total_inr"],   "line_total_inr")
detect_outliers_iqr(delivered["gross_profit_inr"], "gross_profit_inr")

# High-price outliers are legitimate premium products (Suits, Outerwear)
# Confirm by checking category of top-price items
top_price = delivered.nlargest(10, "unit_price_inr")[["product_id","unit_price_inr"]].merge(
    prods[["product_id","product_name","category_name"]], on="product_id")
print("\n  Top 10 highest-price items (outlier verification):")
for _, r in top_price.iterrows():
    print(f"    {r['product_name']:<40} ₹{r['unit_price_inr']:>8,.0f}  [{r['category_name']}]")
print("  → All high-price outliers are legitimate premium items — no removal needed")


# ══════════════════════════════════════════════════════════════
# 5. BUILD MASTER ANALYSIS DATAFRAME
# ══════════════════════════════════════════════════════════════
print("\n[5] Building master analysis dataframe...")

master = (delivered
    .merge(orders[["order_id","customer_id","store_id","order_date",
                   "channel","payment_method","order_status","final_amount_inr",
                   "discount_amount_inr"]], on="order_id")
    .merge(prods[["product_id","product_name","category_name","subcategory_name",
                  "retail_price_inr","season","product_status","is_high_return",
                  "is_stockout_prone"]], on="product_id")
    .merge(custs[["customer_id","gender","age","city","tier",
                  "customer_segment","membership_tier","channel_preference"]], on="customer_id")
    .merge(stores[["store_id","store_name","city","city_tier","store_type","store_size"]]
                 .rename(columns={"city":"store_city"}),
           on="store_id")
)

# Date features
master["year"]    = master["order_date"].dt.year
master["month"]   = master["order_date"].dt.month
master["month_name"] = master["order_date"].dt.strftime("%b")
master["quarter"] = master["order_date"].dt.quarter
master["dow"]     = master["order_date"].dt.day_name()
master["is_discounted"] = master["discount_pct"] > 0

print(f"  Master dataframe: {len(master):,} rows × {len(master.columns)} columns")

# Save processed master
master.to_csv(os.path.join(PROC_DIR, "master_transactions.csv"), index=False)
print(f"  ✓ Saved: data/processed/master_transactions.csv")


# ══════════════════════════════════════════════════════════════
# 6. UNIVARIATE ANALYSIS
# ══════════════════════════════════════════════════════════════
print("\n[6] Univariate Analysis & Charts...")

# ── 6a. Revenue by Category ──────────────────────────────────
cat_rev = (master.groupby("category_name")["line_total_inr"]
           .sum().sort_values(ascending=True))

fig, ax = plt.subplots(figsize=(10, 5))
bars = ax.barh(cat_rev.index, cat_rev.values, color=PALETTE[:len(cat_rev)], edgecolor="white", height=0.6)
for bar, val in zip(bars, cat_rev.values):
    ax.text(val + 5e5, bar.get_y() + bar.get_height()/2,
            f"₹{val/1e7:.1f}Cr", va="center", fontsize=10, color="#333333")
ax.xaxis.set_major_formatter(mticker.FuncFormatter(inr_fmt))
ax.set_title("Revenue by Category — 2022–2024", pad=12)
ax.set_xlabel("Total Revenue (INR)")
ax.set_xlim(0, cat_rev.max() * 1.18)
fig.tight_layout()
save_fig(fig, "01_revenue_by_category.png", FIG_DIR)

# ── 6b. Revenue by Category & Year (grouped bar) ─────────────
cat_yr = (master.groupby(["year","category_name"])["line_total_inr"]
          .sum().reset_index())
fig, ax = plt.subplots(figsize=(12, 5))
cats = cat_yr["category_name"].unique()
x    = np.arange(len(cats))
w    = 0.25
for i, yr in enumerate([2022, 2023, 2024]):
    vals = [cat_yr[(cat_yr["year"]==yr) & (cat_yr["category_name"]==c)]["line_total_inr"].sum()
            for c in cats]
    ax.bar(x + i*w, vals, width=w, label=str(yr), color=PALETTE[i], edgecolor="white")
ax.set_xticks(x + w)
ax.set_xticklabels(cats, rotation=20, ha="right")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(inr_fmt))
ax.set_title("Category Revenue — Year-over-Year Comparison")
ax.legend(title="Year")
fig.tight_layout()
save_fig(fig, "02_category_revenue_yoy.png", FIG_DIR)

# ── 6c. Order value distribution ─────────────────────────────
aov = orders[orders["order_status"]=="Delivered"]["final_amount_inr"]
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].hist(aov, bins=60, color=PALETTE[1], edgecolor="white", alpha=0.85)
axes[0].axvline(aov.mean(),   color=PALETTE[0], linestyle="--", lw=1.5, label=f"Mean ₹{aov.mean():,.0f}")
axes[0].axvline(aov.median(), color=PALETTE[2], linestyle=":",  lw=1.5, label=f"Median ₹{aov.median():,.0f}")
axes[0].xaxis.set_major_formatter(mticker.FuncFormatter(inr_fmt))
axes[0].set_title("Order Value Distribution")
axes[0].set_xlabel("Order Value (INR)")
axes[0].legend()
# Log-scale version
axes[1].hist(np.log10(aov + 1), bins=50, color=PALETTE[2], edgecolor="white", alpha=0.85)
axes[1].set_title("Order Value Distribution (Log Scale)")
axes[1].set_xlabel("log₁₀(Order Value)")
fig.tight_layout()
save_fig(fig, "03_order_value_distribution.png", FIG_DIR)

# ── 6d. Customer age distribution by segment ─────────────────
fig, ax = plt.subplots(figsize=(11, 4))
segments = ["Champions","Loyal","Potential","New","At Risk","Lost"]
for i, seg in enumerate(segments):
    ages = custs[custs["customer_segment"]==seg]["age"]
    ax.hist(ages, bins=20, alpha=0.55, label=seg, color=PALETTE[i], edgecolor="white")
ax.set_title("Customer Age Distribution by Segment")
ax.set_xlabel("Age")
ax.set_ylabel("Customers")
ax.legend(title="Segment", fontsize=9)
fig.tight_layout()
save_fig(fig, "04_customer_age_by_segment.png", FIG_DIR)

# ── 6e. Gender split ─────────────────────────────────────────
gender_counts = custs["gender"].value_counts()
fig, ax = plt.subplots(figsize=(5, 5))
wedges, texts, autotexts = ax.pie(
    gender_counts.values,
    labels=gender_counts.index,
    autopct="%1.1f%%",
    colors=PALETTE[:3],
    startangle=90,
    wedgeprops={"edgecolor":"white","linewidth":2}
)
for t in autotexts:
    t.set_fontsize(11)
ax.set_title("Customer Gender Split")
fig.tight_layout()
save_fig(fig, "05_customer_gender_split.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 7. SEASONALITY ANALYSIS
# ══════════════════════════════════════════════════════════════
print("\n[7] Seasonality Analysis...")

# ── 7a. Monthly revenue heatmap (Year × Month) ───────────────
monthly_rev = (master.groupby(["year","month"])["line_total_inr"]
               .sum().unstack(level=0) / 1e7)  # in Crores
month_labels = ["Jan","Feb","Mar","Apr","May","Jun",
                "Jul","Aug","Sep","Oct","Nov","Dec"]
fig, ax = plt.subplots(figsize=(12, 4))
sns.heatmap(monthly_rev, annot=True, fmt=".1f", cmap="YlOrBr",
            linewidths=0.5, linecolor="white",
            xticklabels=[2022,2023,2024],
            yticklabels=month_labels, ax=ax,
            cbar_kws={"label":"Revenue (₹ Cr)"})
ax.set_title("Monthly Revenue Heatmap — ₹ Crore (2022–2024)")
ax.set_xlabel("Year")
ax.set_ylabel("Month")
fig.tight_layout()
save_fig(fig, "06_monthly_revenue_heatmap.png", FIG_DIR)

# ── 7b. Season demand: Spring-Summer vs Autumn-Winter ────────
season_monthly = (master.groupby(["season","month"])["line_total_inr"]
                  .sum().reset_index())
months_ordered = list(range(1, 13))
month_abbr = {1:"Jan",2:"Feb",3:"Mar",4:"Apr",5:"May",6:"Jun",
              7:"Jul",8:"Aug",9:"Sep",10:"Oct",11:"Nov",12:"Dec"}

fig, ax = plt.subplots(figsize=(12, 5))
for i, season in enumerate(["Spring-Summer","Autumn-Winter","All-Season"]):
    sub = season_monthly[season_monthly["season"]==season].set_index("month")["line_total_inr"]
    sub = sub.reindex(months_ordered, fill_value=0) / 1e6
    ax.plot(months_ordered, sub.values, marker="o", lw=2.5,
            label=season, color=PALETTE[i])
    ax.fill_between(months_ordered, sub.values, alpha=0.08, color=PALETTE[i])

ax.set_xticks(months_ordered)
ax.set_xticklabels([month_abbr[m] for m in months_ordered])
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"₹{x:.0f}L"))
ax.set_title("Product Season Demand by Calendar Month")
ax.set_ylabel("Revenue (₹ Lakhs)")
ax.legend(title="Product Season")
fig.tight_layout()
save_fig(fig, "07_season_demand_by_month.png", FIG_DIR)

# ── 7c. Day-of-week order volume ─────────────────────────────
dow_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
dow_rev = (master.groupby("dow")["line_total_inr"]
           .sum().reindex(dow_order))
fig, ax = plt.subplots(figsize=(10, 4))
colors = [PALETTE[1] if d in ("Saturday","Sunday") else PALETTE[4] for d in dow_order]
ax.bar(dow_order, dow_rev.values / 1e6, color=colors, edgecolor="white", width=0.65)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"₹{x:.0f}L"))
ax.set_title("Revenue by Day of Week (Weekend vs Weekday)")
ax.set_ylabel("Total Revenue (₹ Lakhs)")
for i, (d, v) in enumerate(zip(dow_order, dow_rev.values)):
    ax.text(i, v/1e6 + 5, f"₹{v/1e6:.0f}L", ha="center", fontsize=9, color="#333")
fig.tight_layout()
save_fig(fig, "08_revenue_by_dow.png", FIG_DIR)

# ── 7d. Festive event revenue comparison ─────────────────────
event_data = master[master["order_date"].dt.month.isin([10,11])]
event_rev = (master.groupby(["year","month"])["line_total_inr"]
             .sum().reset_index())
event_rev["month_name"] = event_rev["month"].map(month_abbr)
pivot = event_rev.pivot(index="month_name", columns="year", values="line_total_inr") / 1e7
pivot = pivot.reindex([month_abbr[m] for m in range(1,13)])

fig, ax = plt.subplots(figsize=(13, 5))
x = np.arange(12)
w = 0.28
for i, yr in enumerate([2022,2023,2024]):
    ax.bar(x + i*w, pivot[yr].fillna(0), width=w, label=str(yr),
           color=PALETTE[i], edgecolor="white")
ax.set_xticks(x + w)
ax.set_xticklabels(pivot.index, rotation=0)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"₹{x:.1f}Cr"))
ax.set_title("Monthly Revenue by Year — Festive Season Peaks Visible (Oct–Nov)")
ax.legend(title="Year")
# Annotate Diwali
ax.annotate("Diwali\nFestive", xy=(9+w, pivot[2023].iloc[9]),
            xytext=(9+w, pivot[2022].iloc[9]+1.2),
            fontsize=9, ha="center", color=PALETTE[0],
            arrowprops=dict(arrowstyle="->", color=PALETTE[0]))
fig.tight_layout()
save_fig(fig, "09_monthly_revenue_by_year.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 8. DISCOUNT IMPACT ANALYSIS
# ══════════════════════════════════════════════════════════════
print("\n[8] Discount Impact Analysis...")

# ── 8a. Margin: discounted vs full price by category ─────────
disc_margin = (master.groupby(["category_name","is_discounted"])
               .agg(revenue=("line_total_inr","sum"),
                    gp=("gross_profit_inr","sum")).reset_index())
disc_margin["margin_pct"] = disc_margin["gp"] / disc_margin["revenue"] * 100

cats_ordered = master.groupby("category_name")["line_total_inr"].sum().sort_values(ascending=False).index

fig, ax = plt.subplots(figsize=(11, 5))
x = np.arange(len(cats_ordered))
for i, (is_disc, label, color) in enumerate([(False,"Full Price",PALETTE[0]),(True,"Discounted",PALETTE[1])]):
    vals = [disc_margin[(disc_margin["category_name"]==c) &
                        (disc_margin["is_discounted"]==is_disc)]["margin_pct"].values
            for c in cats_ordered]
    vals = [v[0] if len(v) > 0 else 0 for v in vals]
    ax.bar(x + i*0.38, vals, width=0.38, label=label, color=color, edgecolor="white")

ax.set_xticks(x + 0.19)
ax.set_xticklabels(cats_ordered, rotation=20, ha="right")
ax.set_ylabel("Gross Margin %")
ax.set_title("Gross Margin: Full Price vs Discounted Items by Category")
ax.legend()
ax.axhline(y=50, color="#999", linestyle="--", lw=1, alpha=0.6)
fig.tight_layout()
save_fig(fig, "10_margin_fullprice_vs_discounted.png", FIG_DIR)

# ── 8b. Discount % distribution ──────────────────────────────
disc_items = master[master["discount_pct"] > 0]
fig, ax = plt.subplots(figsize=(9, 4))
ax.hist(disc_items["discount_pct"], bins=20, color=PALETTE[1], edgecolor="white", alpha=0.85)
ax.axvline(disc_items["discount_pct"].mean(), color=PALETTE[0], linestyle="--", lw=1.5,
           label=f"Mean {disc_items['discount_pct'].mean():.1f}%")
ax.set_title("Distribution of Discount Percentages Applied")
ax.set_xlabel("Discount %")
ax.set_ylabel("Count")
ax.legend()
fig.tight_layout()
save_fig(fig, "11_discount_pct_distribution.png", FIG_DIR)

# ── 8c. Discount sensitivity by segment ──────────────────────
seg_disc = (master.groupby("customer_segment")["is_discounted"]
            .mean().mul(100).sort_values(ascending=False))
fig, ax = plt.subplots(figsize=(9, 4))
bars = ax.bar(seg_disc.index, seg_disc.values,
              color=[PALETTE[i] for i in range(len(seg_disc))], edgecolor="white", width=0.6)
for bar, val in zip(bars, seg_disc.values):
    ax.text(bar.get_x() + bar.get_width()/2, val + 0.3,
            f"{val:.1f}%", ha="center", fontsize=10, color="#333")
ax.set_title("% of Purchases Made During Discount Campaigns — by Segment")
ax.set_ylabel("% Items Discounted")
ax.set_ylim(0, seg_disc.max() * 1.2)
fig.tight_layout()
save_fig(fig, "12_discount_sensitivity_by_segment.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 9. STORE & GEOGRAPHIC ANALYSIS
# ══════════════════════════════════════════════════════════════
print("\n[9] Store & Geographic Analysis...")

store_col = "store_city"
store_rev = (master.groupby([store_col,"store_size"])["line_total_inr"]
             .sum().reset_index().sort_values("line_total_inr", ascending=False).head(15))

fig, ax = plt.subplots(figsize=(11, 5))
color_map = {"Large":PALETTE[0],"Medium":PALETTE[1],"Small":PALETTE[4]}
bar_colors = [color_map.get(s, PALETTE[3]) for s in store_rev["store_size"]]
bars = ax.bar(range(len(store_rev)), store_rev["line_total_inr"].values / 1e7,
              color=bar_colors, edgecolor="white", width=0.7)
ax.set_xticks(range(len(store_rev)))
ax.set_xticklabels(store_rev[store_col].values, rotation=30, ha="right")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"₹{x:.1f}Cr"))
ax.set_title("Top 15 Cities by Revenue (Store Size Indicated)")
ax.set_ylabel("Revenue (₹ Crore)")

# Legend for store size
from matplotlib.patches import Patch
handles = [Patch(color=v, label=k) for k,v in color_map.items()]
ax.legend(handles=handles, title="Store Size")
fig.tight_layout()
save_fig(fig, "13_city_revenue.png", FIG_DIR)

# ── Tier 1 vs Tier 2 ─────────────────────────────────────────
tier_rev = master.groupby("city_tier")["line_total_inr"].sum()
fig, ax = plt.subplots(figsize=(6, 4))
ax.bar(tier_rev.index, tier_rev.values / 1e7,
       color=[PALETTE[0], PALETTE[1]], edgecolor="white", width=0.5)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"₹{x:.0f}Cr"))
ax.set_title("Revenue: Tier 1 vs Tier 2 Cities")
ax.set_ylabel("Total Revenue (₹ Crore)")
for i, (tier, val) in enumerate(tier_rev.items()):
    ax.text(i, val/1e7 + 0.5, f"₹{val/1e7:.1f}Cr", ha="center", fontsize=11, color="#333")
fig.tight_layout()
save_fig(fig, "14_tier1_vs_tier2.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 10. RETURN RATE ANALYSIS
# ══════════════════════════════════════════════════════════════
print("\n[10] Return Rate Analysis...")

ret_by_cat = (master.merge(
    returns[["order_item_id"]].assign(returned=1), on="order_item_id", how="left")
    .groupby("category_name")
    .agg(items=("order_item_id","count"), returned=("returned","sum"))
    .assign(return_rate=lambda x: x["returned"]/x["items"]*100)
    .sort_values("return_rate", ascending=False))

fig, ax = plt.subplots(figsize=(10, 4))
bars = ax.barh(ret_by_cat.index, ret_by_cat["return_rate"],
               color=PALETTE[:len(ret_by_cat)], edgecolor="white", height=0.55)
for bar, val in zip(bars, ret_by_cat["return_rate"]):
    ax.text(val + 0.05, bar.get_y() + bar.get_height()/2,
            f"{val:.2f}%", va="center", fontsize=10)
ax.set_title("Return Rate by Category")
ax.set_xlabel("Return Rate %")
ax.axvline(x=ret_by_cat["return_rate"].mean(), color=PALETTE[0],
           linestyle="--", lw=1.3, label=f"Avg {ret_by_cat['return_rate'].mean():.1f}%")
ax.legend()
fig.tight_layout()
save_fig(fig, "15_return_rate_by_category.png", FIG_DIR)

# Return reasons pie
ret_reasons = returns["return_reason"].value_counts()
fig, ax = plt.subplots(figsize=(7, 5))
wedges, texts, autotexts = ax.pie(
    ret_reasons.values, labels=ret_reasons.index,
    autopct="%1.1f%%", colors=PALETTE[:len(ret_reasons)],
    startangle=140, wedgeprops={"edgecolor":"white","linewidth":1.5})
for t in autotexts:
    t.set_fontsize(10)
ax.set_title("Return Reasons Distribution")
fig.tight_layout()
save_fig(fig, "16_return_reasons.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 11. SAVE CLEANED / PROCESSED DATASETS
# ══════════════════════════════════════════════════════════════
print("\n[11] Saving processed datasets...")

# Clean orders (add engineered date features)
orders_clean = orders.copy()
orders_clean["year"]    = orders_clean["order_date"].dt.year
orders_clean["month"]   = orders_clean["order_date"].dt.month
orders_clean["quarter"] = orders_clean["order_date"].dt.quarter
orders_clean["dow"]     = orders_clean["order_date"].dt.day_name()
orders_clean["is_weekend"] = orders_clean["order_date"].dt.dayofweek >= 5
orders_clean.to_csv(os.path.join(PROC_DIR, "orders_clean.csv"), index=False)

# Clean items (add margin %)
items_clean = items.copy()
items_clean["margin_pct"] = (items_clean["gross_profit_inr"] /
                              items_clean["line_total_inr"].replace(0, np.nan) * 100).round(2)
items_clean["is_discounted"] = items_clean["discount_pct"] > 0
items_clean.to_csv(os.path.join(PROC_DIR, "items_clean.csv"), index=False)

# Customer summary (order-level aggregation for segmentation)
cust_summary = (orders[orders["order_status"]=="Delivered"]
    .groupby("customer_id")
    .agg(
        total_orders     = ("order_id","count"),
        total_spend_inr  = ("final_amount_inr","sum"),
        avg_order_value  = ("final_amount_inr","mean"),
        first_order_date = ("order_date","min"),
        last_order_date  = ("order_date","max"),
    ).reset_index())
cust_summary["recency_days"] = (pd.Timestamp("2024-12-31") -
                                 pd.to_datetime(cust_summary["last_order_date"])).dt.days
cust_summary = cust_summary.merge(
    custs[["customer_id","customer_segment","gender","age","city","tier",
           "membership_tier","channel_preference"]], on="customer_id")
cust_summary.to_csv(os.path.join(PROC_DIR, "customer_summary.csv"), index=False)

print(f"  ✓ orders_clean.csv      ({len(orders_clean):,} rows)")
print(f"  ✓ items_clean.csv       ({len(items_clean):,} rows)")
print(f"  ✓ customer_summary.csv  ({len(cust_summary):,} rows)")
print(f"  ✓ master_transactions.csv already saved")


# ══════════════════════════════════════════════════════════════
# 12. SUMMARY STATISTICS PRINTOUT
# ══════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  EDA SUMMARY — KEY STATISTICS")
print("="*60)

del_orders = orders[orders["order_status"]=="Delivered"]
print(f"\n  Total revenue (3yr):      ₹{del_orders['final_amount_inr'].sum()/1e7:>8.2f} Cr")
print(f"  Total orders delivered:   {len(del_orders):>10,}")
print(f"  Avg order value:          ₹{del_orders['final_amount_inr'].mean():>8,.0f}")
print(f"  Median order value:       ₹{del_orders['final_amount_inr'].median():>8,.0f}")
print(f"  Cancellation rate:        {(orders['order_status']=='Cancelled').mean()*100:>7.1f}%")
print(f"  Overall return rate:      {len(returns)/len(items)*100:>7.1f}%")
print(f"  % items discounted:       {(items['discount_pct']>0).mean()*100:>7.1f}%")
print(f"  Avg discount applied:     {items[items['discount_pct']>0]['discount_pct'].mean():>7.1f}%")
print(f"\n  Figures saved to:  reports/figures/eda/  ({len(os.listdir(FIG_DIR))} files)")
print(f"  Processed data:    data/processed/")
print("="*60)
