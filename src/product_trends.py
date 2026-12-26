"""
Zara Intelligence — Product Trend Analysis Module
==================================================
Covers:
  1.  Category revenue trends & YoY growth
  2.  Sub-category deep-dive
  3.  Top / bottom product performance
  4.  Product season vs calendar month demand
  5.  Colour trend analysis
  6.  Size distribution by category
  7.  Price-band analysis
  8.  Product lifecycle (Active / Discontinued / Clearance)
  9.  High-return product identification
  10. Discount depth by category & product status

Outputs
-------
  data/processed/product_performance.csv
  reports/figures/product_trends/   (14 charts)
"""

import os, sys, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.dates as mdates
import seaborn as sns

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from eda_utils import set_style, save_fig, inr_fmt

set_style()

PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
RAW_DIR  = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
FIG_DIR  = os.path.join(os.path.dirname(__file__), "..", "reports", "figures", "product_trends")
os.makedirs(FIG_DIR, exist_ok=True)

PALETTE  = ["#1a1a1a","#c9a84c","#8b7355","#d4c5a9","#6b6b6b",
            "#e8dcc8","#b5945a","#4a4a4a","#f0e6d3","#7a6a55"]
BG       = "#fafaf8"

MONTH_ABBR   = {1:"Jan",2:"Feb",3:"Mar",4:"Apr",5:"May",6:"Jun",
                7:"Jul",8:"Aug",9:"Sep",10:"Oct",11:"Nov",12:"Dec"}
MONTH_ORDER  = list(MONTH_ABBR.values())
CAT_ORDER    = ["Women's Clothing","Men's Clothing","Kids' Clothing",
                "Accessories","Footwear","Home"]


# ══════════════════════════════════════════════════════════════
# LOAD
# ══════════════════════════════════════════════════════════════

def load_data():
    master = pd.read_csv(os.path.join(PROC_DIR, "master_transactions.csv"),
                         parse_dates=["order_date"])
    prods  = pd.read_csv(os.path.join(RAW_DIR,  "products.csv"))
    rets   = pd.read_csv(os.path.join(RAW_DIR,  "returns.csv"))

    # Clean duplicate status column
    if "order_status_x" in master.columns:
        master = master.drop(columns=["order_status_x"])
        master = master.rename(columns={"order_status_y": "order_status"})

    print(f"  Master: {len(master):,} rows")
    print(f"  Products: {len(prods):,} rows")
    print(f"  Returns: {len(rets):,} rows")
    return master, prods, rets


# ══════════════════════════════════════════════════════════════
# 1. CATEGORY REVENUE TREND
# ══════════════════════════════════════════════════════════════

def plot_category_revenue_trend(master: pd.DataFrame):
    """Monthly revenue line chart per category — 36-month view."""
    monthly = (master.groupby(["year","month","category_name"])["line_total_inr"]
               .sum().reset_index())
    monthly["period"] = pd.to_datetime(
        monthly["year"].astype(str) + "-" + monthly["month"].astype(str).str.zfill(2) + "-01")
    monthly = monthly.sort_values("period")

    fig, ax = plt.subplots(figsize=(14, 5))
    for i, cat in enumerate(CAT_ORDER):
        sub = monthly[monthly["category_name"] == cat]
        ax.plot(sub["period"], sub["line_total_inr"] / 1e6,
                marker="o", markersize=3, lw=2, label=cat, color=PALETTE[i])

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b'%y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"₹{x:.0f}L"))
    ax.set_title("Monthly Revenue Trend by Category — Jan 2022 to Dec 2024")
    ax.set_ylabel("Revenue (₹ Lakhs)")
    ax.legend(title="Category", fontsize=9, ncol=2)
    plt.xticks(rotation=30, ha="right")
    fig.tight_layout()
    save_fig(fig, "01_category_revenue_trend.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 2. YoY CATEGORY GROWTH
# ══════════════════════════════════════════════════════════════

def plot_yoy_growth(master: pd.DataFrame):
    """Grouped bar: revenue per category per year + growth labels."""
    yr_cat = (master.groupby(["year","category_name"])["line_total_inr"]
              .sum().reset_index())

    # Compute YoY growth
    pivot = yr_cat.pivot(index="category_name", columns="year", values="line_total_inr").fillna(0)
    pivot["growth_22_23"] = (pivot[2023] - pivot[2022]) / pivot[2022] * 100
    pivot["growth_23_24"] = (pivot[2024] - pivot[2023]) / pivot[2023] * 100
    pivot = pivot.reindex(CAT_ORDER)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # Left: grouped bars
    x, w = np.arange(len(CAT_ORDER)), 0.26
    for i, yr in enumerate([2022, 2023, 2024]):
        axes[0].bar(x + i*w, pivot[yr].values / 1e7, width=w,
                    label=str(yr), color=PALETTE[i], edgecolor="white")
    axes[0].set_xticks(x + w)
    axes[0].set_xticklabels(CAT_ORDER, rotation=22, ha="right", fontsize=9)
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.1f}Cr"))
    axes[0].set_title("Category Revenue by Year")
    axes[0].legend(title="Year")

    # Right: growth rates
    growth_df = pd.DataFrame({
        "2022→2023": pivot["growth_22_23"],
        "2023→2024": pivot["growth_23_24"],
    })
    colors_g = ["#c9a84c","#8b7355"]
    x2 = np.arange(len(CAT_ORDER))
    for i, (col, color) in enumerate(zip(growth_df.columns, colors_g)):
        bars = axes[1].bar(x2 + i*0.38, growth_df[col].values, width=0.38,
                           label=col, color=color, edgecolor="white")
        for bar, val in zip(bars, growth_df[col].values):
            axes[1].text(bar.get_x() + bar.get_width()/2,
                         bar.get_height() + (0.3 if val >= 0 else -1.2),
                         f"{val:+.1f}%", ha="center", fontsize=8, color="#333")
    axes[1].set_xticks(x2 + 0.19)
    axes[1].set_xticklabels(CAT_ORDER, rotation=22, ha="right", fontsize=9)
    axes[1].set_ylabel("YoY Growth %")
    axes[1].set_title("Year-over-Year Revenue Growth by Category")
    axes[1].axhline(0, color="#aaa", lw=1)
    axes[1].legend()

    fig.suptitle("Category Performance — Revenue & Growth", fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "02_category_yoy_growth.png", FIG_DIR)
    return pivot


# ══════════════════════════════════════════════════════════════
# 3. TOP & BOTTOM PRODUCTS
# ══════════════════════════════════════════════════════════════

def plot_top_bottom_products(master: pd.DataFrame):
    """Top 15 and bottom 15 products by revenue."""
    prod_rev = (master.groupby(["product_id","product_name","category_name"])
                .agg(revenue=("line_total_inr","sum"),
                     units=("quantity","sum"),
                     margin=("gross_profit_inr","sum"))
                .reset_index())
    prod_rev["margin_pct"] = prod_rev["margin"] / prod_rev["revenue"] * 100

    top15    = prod_rev.nlargest(15, "revenue")
    bottom15 = prod_rev[prod_rev["units"] > 10].nsmallest(15, "revenue")

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    for ax, df, title, color in [
        (axes[0], top15,    "Top 15 Products by Revenue",    PALETTE[0]),
        (axes[1], bottom15, "Bottom 15 Products by Revenue", PALETTE[4]),
    ]:
        df_sorted = df.sort_values("revenue")
        labels = [f"{n[:28]}…" if len(n)>30 else n for n in df_sorted["product_name"]]
        bars = ax.barh(labels, df_sorted["revenue"] / 1e6,
                       color=color, edgecolor="white", height=0.65, alpha=0.85)
        for bar, val in zip(bars, df_sorted["revenue"] / 1e6):
            ax.text(val + 0.05, bar.get_y() + bar.get_height()/2,
                    f"₹{val:.1f}L", va="center", fontsize=8)
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.0f}L"))
        ax.set_title(title)
    fig.tight_layout()
    save_fig(fig, "03_top_bottom_products.png", FIG_DIR)
    return prod_rev


# ══════════════════════════════════════════════════════════════
# 4. SUB-CATEGORY TREEMAP (simulated with nested bar)
# ══════════════════════════════════════════════════════════════

def plot_subcategory_revenue(master: pd.DataFrame):
    """Horizontal stacked bar: each category broken into sub-categories."""
    subcat = (master.groupby(["category_name","subcategory_name"])["line_total_inr"]
              .sum().reset_index())
    subcat = subcat.sort_values(["category_name","line_total_inr"], ascending=[True, False])

    fig, ax = plt.subplots(figsize=(13, 6))
    y_pos, y_labels, bar_colors = [], [], []
    idx = 0
    color_cycle = PALETTE * 5

    for cat in CAT_ORDER:
        sub = subcat[subcat["category_name"] == cat]
        for _, row in sub.iterrows():
            y_pos.append(idx)
            y_labels.append(f"  {row['subcategory_name']}")
            bar_val = row["line_total_inr"] / 1e6
            ax.barh(idx, bar_val, color=color_cycle[CAT_ORDER.index(cat)],
                    edgecolor="white", height=0.7, alpha=0.85)
            ax.text(bar_val + 0.3, idx, f"₹{bar_val:.0f}L", va="center", fontsize=8.5)
            idx += 1
        # Category label separator
        ax.axhline(idx - 0.5, color="#ddd", lw=0.8)
        ax.text(-3, idx - len(sub)/2 - 0.5, cat, va="center",
                fontsize=9, fontweight="bold", color="#333", rotation=0)
        idx += 0.5

    ax.set_yticks(y_pos)
    ax.set_yticklabels(y_labels, fontsize=9)
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.0f}L"))
    ax.set_title("Sub-Category Revenue Breakdown", pad=12)
    ax.set_xlabel("Total Revenue (₹ Lakhs)")
    fig.tight_layout()
    save_fig(fig, "04_subcategory_revenue.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 5. PRODUCT SEASON vs CALENDAR DEMAND
# ══════════════════════════════════════════════════════════════

def plot_season_vs_calendar(master: pd.DataFrame):
    """
    For each product season tag, show how monthly demand rises/falls.
    Key analytical output: validates that embedded seasonality works.
    """
    season_monthly = (master.groupby(["season","month"])["line_total_inr"]
                      .sum().reset_index())
    season_monthly["month_name"] = season_monthly["month"].map(MONTH_ABBR)

    fig, axes = plt.subplots(1, 3, figsize=(16, 4), sharey=False)
    seasons = ["Spring-Summer", "Autumn-Winter", "All-Season"]
    titles  = ["Spring-Summer Products\n(Peak: Mar–Jun)",
               "Autumn-Winter Products\n(Peak: Oct–Jan)",
               "All-Season Products\n(Stable demand)"]

    for ax, season, title, color in zip(axes, seasons, titles, PALETTE):
        sub = season_monthly[season_monthly["season"] == season].sort_values("month")
        vals = sub["line_total_inr"].values / 1e6

        # Bar + line overlay
        bars = ax.bar(range(12), vals, color=color, alpha=0.6,
                      edgecolor="white", width=0.7)
        ax.plot(range(12), vals, color=color, lw=2.5, marker="o", markersize=5)
        ax.set_xticks(range(12))
        ax.set_xticklabels(MONTH_ORDER, rotation=45, ha="right", fontsize=8)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.0f}L"))
        ax.set_title(title, fontsize=11)
        ax.set_ylabel("Revenue (₹ Lakhs)")

        # Shade peak months
        if season == "Spring-Summer":
            for m in [2, 3, 4, 5]:    # Mar–Jun (0-indexed 2–5)
                ax.axvspan(m - 0.4, m + 0.4, alpha=0.08, color=color)
        elif season == "Autumn-Winter":
            for m in [9, 10, 11, 0]:  # Oct–Jan
                if m == 0:
                    ax.axvspan(-0.4, 0.4, alpha=0.08, color=color)
                else:
                    ax.axvspan(m - 0.4, m + 0.4, alpha=0.08, color=color)

    fig.suptitle("Product Season Demand vs Calendar Month", fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "05_product_season_vs_calendar.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 6. COLOUR TREND ANALYSIS
# ══════════════════════════════════════════════════════════════

def plot_colour_trends(master: pd.DataFrame):
    """Top colours overall + colour preference by category."""
    colour_rev = (master.groupby("colour")["line_total_inr"]
                  .sum().sort_values(ascending=False).head(15))

    fig, axes = plt.subplots(1, 2, figsize=(15, 5))

    # Left: top colours bar
    bars = axes[0].barh(colour_rev.index[::-1], colour_rev.values[::-1] / 1e6,
                         color=PALETTE[1], edgecolor="white", height=0.65, alpha=0.85)
    for bar, val in zip(bars, colour_rev.values[::-1] / 1e6):
        axes[0].text(val + 0.1, bar.get_y() + bar.get_height()/2,
                     f"₹{val:.0f}L", va="center", fontsize=9)
    axes[0].xaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.0f}L"))
    axes[0].set_title("Top 15 Colours by Revenue")

    # Right: heatmap — category × top 8 colours
    top8 = colour_rev.head(8).index.tolist()
    cat_colour = (master[master["colour"].isin(top8)]
                  .groupby(["category_name","colour"])["line_total_inr"]
                  .sum().unstack(fill_value=0))
    cat_colour = cat_colour.reindex(index=CAT_ORDER).fillna(0) / 1e6

    sns.heatmap(cat_colour, annot=True, fmt=".0f", cmap="YlOrBr",
                linewidths=0.5, linecolor="white", ax=axes[1],
                cbar_kws={"label":"Revenue (₹ Lakhs)"})
    axes[1].set_title("Category × Colour Revenue Heatmap (₹ Lakhs)")
    axes[1].set_xlabel("Colour")
    axes[1].set_ylabel("")

    fig.suptitle("Colour Trend Analysis", fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "06_colour_trends.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 7. SIZE DISTRIBUTION
# ══════════════════════════════════════════════════════════════

def plot_size_distribution(master: pd.DataFrame):
    """Size share for Women's and Men's clothing — most important for inventory."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 4))
    clothing_cats = ["Women's Clothing", "Men's Clothing"]
    size_order_clothing = ["XS","S","M","L","XL","XXL"]

    for ax, cat in zip(axes, clothing_cats):
        sub = master[master["category_name"] == cat]
        size_counts = sub.groupby("size")["quantity"].sum()
        # Keep only standard clothing sizes
        size_counts = size_counts.reindex(size_order_clothing, fill_value=0)
        pcts = size_counts / size_counts.sum() * 100

        bars = ax.bar(size_counts.index, pcts.values,
                      color=PALETTE[:len(size_counts)], edgecolor="white", width=0.65)
        for bar, val in zip(bars, pcts.values):
            ax.text(bar.get_x() + bar.get_width()/2, val + 0.3,
                    f"{val:.1f}%", ha="center", fontsize=10, color="#333")
        ax.set_title(f"{cat} — Size Distribution")
        ax.set_ylabel("% of Units Sold")
        ax.set_ylim(0, pcts.max() * 1.2)

    fig.suptitle("Size Distribution by Category", fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "07_size_distribution.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 8. PRICE-BAND ANALYSIS
# ══════════════════════════════════════════════════════════════

def plot_price_bands(master: pd.DataFrame, prods: pd.DataFrame):
    """Revenue and volume split by price band (₹ ranges)."""
    bins   = [0, 1000, 2500, 5000, 8000, 15000, 25000]
    labels = ["<₹1K","₹1K–2.5K","₹2.5K–5K","₹5K–8K","₹8K–15K",">₹15K"]

    master_pb = master.copy()
    master_pb["price_band"] = pd.cut(master_pb["unit_price_inr"], bins=bins, labels=labels)

    pb_summary = (master_pb.groupby("price_band", observed=True)
                  .agg(revenue=("line_total_inr","sum"),
                       units=("quantity","sum"),
                       margin_sum=("gross_profit_inr","sum"))
                  .reset_index())
    pb_summary["margin_pct"] = pb_summary["margin_sum"] / pb_summary["revenue"] * 100

    fig, axes = plt.subplots(1, 3, figsize=(15, 4))

    # Revenue
    axes[0].bar(pb_summary["price_band"], pb_summary["revenue"] / 1e7,
                color=PALETTE[:len(pb_summary)], edgecolor="white", width=0.65)
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.1f}Cr"))
    axes[0].set_title("Revenue by Price Band")
    axes[0].set_ylabel("Revenue (₹ Crore)")
    plt.setp(axes[0].get_xticklabels(), rotation=25, ha="right")

    # Units
    axes[1].bar(pb_summary["price_band"], pb_summary["units"],
                color=PALETTE[1], edgecolor="white", width=0.65, alpha=0.85)
    axes[1].set_title("Units Sold by Price Band")
    axes[1].set_ylabel("Units Sold")
    plt.setp(axes[1].get_xticklabels(), rotation=25, ha="right")

    # Margin
    axes[2].bar(pb_summary["price_band"], pb_summary["margin_pct"],
                color=PALETTE[2], edgecolor="white", width=0.65, alpha=0.85)
    for bar, val in zip(axes[2].patches, pb_summary["margin_pct"]):
        axes[2].text(bar.get_x() + bar.get_width()/2, val + 0.3,
                     f"{val:.1f}%", ha="center", fontsize=9)
    axes[2].set_title("Gross Margin % by Price Band")
    axes[2].set_ylabel("Gross Margin %")
    plt.setp(axes[2].get_xticklabels(), rotation=25, ha="right")

    fig.suptitle("Price Band Analysis", fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "08_price_band_analysis.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 9. PRODUCT LIFECYCLE ANALYSIS
# ══════════════════════════════════════════════════════════════

def plot_product_lifecycle(master: pd.DataFrame, prods: pd.DataFrame):
    """Revenue by product status (Active / Discontinued / Clearance)."""
    status_rev = (master.groupby("product_status")["line_total_inr"]
                  .sum().sort_values(ascending=False))
    status_counts = prods["product_status"].value_counts()

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))

    # Revenue share
    wedges, texts, autotexts = axes[0].pie(
        status_rev.values, labels=status_rev.index,
        autopct="%1.1f%%", colors=PALETTE[:3],
        startangle=140, wedgeprops={"edgecolor":"white","linewidth":2})
    for t in autotexts:
        t.set_fontsize(11)
    axes[0].set_title("Revenue Share by Product Status")

    # Product count
    axes[1].bar(status_counts.index, status_counts.values,
                color=PALETTE[:3], edgecolor="white", width=0.5)
    for i, (_, val) in enumerate(status_counts.items()):
        axes[1].text(i, val + 2, str(val), ha="center", fontsize=11, color="#333")
    axes[1].set_title("Product Count by Status")
    axes[1].set_ylabel("Number of Products")

    fig.suptitle("Product Lifecycle Analysis", fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "09_product_lifecycle.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 10. HIGH-RETURN PRODUCTS
# ══════════════════════════════════════════════════════════════

def plot_high_return_products(master: pd.DataFrame, rets: pd.DataFrame):
    """Return rate comparison: flagged vs standard products per category."""
    ret_items = set(rets["order_item_id"])
    master_r  = master.copy()
    master_r["was_returned"] = master_r["order_item_id"].isin(ret_items).astype(int)

    ret_rate = (master_r.groupby(["category_name","is_high_return"])
                .agg(items=("order_item_id","count"),
                     returned=("was_returned","sum"))
                .reset_index())
    ret_rate["return_rate"] = ret_rate["returned"] / ret_rate["items"] * 100
    ret_rate["flag"] = ret_rate["is_high_return"].map({0:"Standard",1:"High-Return Flag"})

    fig, ax = plt.subplots(figsize=(11, 4))
    x = np.arange(len(CAT_ORDER))
    for i, (flag, color) in enumerate([(0, PALETTE[4]), (1, PALETTE[1])]):
        vals = []
        for cat in CAT_ORDER:
            row = ret_rate[(ret_rate["category_name"]==cat) &
                           (ret_rate["is_high_return"]==flag)]
            vals.append(row["return_rate"].values[0] if len(row) > 0 else 0)
        label = "Standard Products" if flag == 0 else "High-Return Flagged Products"
        bars = ax.bar(x + i*0.38, vals, width=0.38, label=label,
                      color=color, edgecolor="white", alpha=0.88)
        for bar, val in zip(bars, vals):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width()/2, val + 0.1,
                        f"{val:.1f}%", ha="center", fontsize=8.5, color="#333")

    ax.set_xticks(x + 0.19)
    ax.set_xticklabels(CAT_ORDER, rotation=20, ha="right")
    ax.set_ylabel("Return Rate %")
    ax.set_title("Return Rate — Standard vs High-Return Flagged Products by Category")
    ax.legend()
    fig.tight_layout()
    save_fig(fig, "10_high_return_products.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 11. DISCOUNT DEPTH BY CATEGORY
# ══════════════════════════════════════════════════════════════

def plot_discount_depth(master: pd.DataFrame):
    """Average discount % and % items discounted per category."""
    disc_all   = master.copy()
    disc_items = disc_all[disc_all["discount_pct"] > 0]

    disc_summary = disc_all.groupby("category_name").apply(
        lambda x: pd.Series({
            "pct_discounted": (x["discount_pct"] > 0).mean() * 100,
            "avg_disc_pct":   x[x["discount_pct"] > 0]["discount_pct"].mean()
                              if (x["discount_pct"] > 0).any() else 0,
            "margin_full":    x[x["discount_pct"]==0]["gross_profit_inr"].sum() /
                              x[x["discount_pct"]==0]["line_total_inr"].sum() * 100
                              if (x["discount_pct"]==0).any() else 0,
            "margin_disc":    x[x["discount_pct"]>0]["gross_profit_inr"].sum() /
                              x[x["discount_pct"]>0]["line_total_inr"].sum() * 100
                              if (x["discount_pct"]>0).any() else 0,
        }), include_groups=False
    ).reindex(CAT_ORDER)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4))

    # Left: % items discounted
    axes[0].bar(disc_summary.index, disc_summary["pct_discounted"],
                color=PALETTE[1], edgecolor="white", width=0.6, alpha=0.88)
    for i, val in enumerate(disc_summary["pct_discounted"]):
        axes[0].text(i, val + 0.2, f"{val:.1f}%", ha="center", fontsize=10, color="#333")
    axes[0].set_title("% Items Sold with a Discount")
    axes[0].set_ylabel("% of Items")
    plt.setp(axes[0].get_xticklabels(), rotation=20, ha="right")

    # Right: margin erosion
    x = np.arange(len(CAT_ORDER))
    axes[1].bar(x - 0.19, disc_summary["margin_full"], width=0.38,
                label="Full Price", color=PALETTE[0], edgecolor="white", alpha=0.85)
    axes[1].bar(x + 0.19, disc_summary["margin_disc"], width=0.38,
                label="Discounted", color=PALETTE[2], edgecolor="white", alpha=0.85)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(CAT_ORDER, rotation=20, ha="right")
    axes[1].set_ylabel("Gross Margin %")
    axes[1].set_title("Gross Margin: Full Price vs Discounted")
    axes[1].legend()

    fig.suptitle("Discount Depth & Margin Impact by Category", fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "11_discount_depth_by_category.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 12. QUARTERLY CATEGORY HEATMAP
# ══════════════════════════════════════════════════════════════

def plot_quarterly_category_heatmap(master: pd.DataFrame):
    """Category × Quarter heatmap — revenue in ₹ Crore."""
    qtr = (master.groupby(["category_name","year","quarter"])["line_total_inr"]
           .sum().reset_index())
    qtr["period"] = qtr["year"].astype(str) + " Q" + qtr["quarter"].astype(str)
    pivot = qtr.pivot_table(index="category_name", columns="period",
                             values="line_total_inr", aggfunc="sum").fillna(0) / 1e7
    pivot = pivot.reindex(CAT_ORDER)
    # Sort columns chronologically
    cols = sorted(pivot.columns, key=lambda x: (int(x[:4]), int(x[-1])))
    pivot = pivot[cols]

    fig, ax = plt.subplots(figsize=(14, 4))
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap="YlOrBr",
                linewidths=0.5, linecolor="white", ax=ax,
                cbar_kws={"label":"Revenue (₹ Cr)"})
    ax.set_title("Revenue by Category × Quarter — ₹ Crore (2022–2024)")
    ax.set_xlabel("")
    ax.set_ylabel("")
    plt.xticks(rotation=30, ha="right")
    fig.tight_layout()
    save_fig(fig, "12_quarterly_category_heatmap.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 13. PRODUCT PERFORMANCE TABLE
# ══════════════════════════════════════════════════════════════

def build_product_performance_table(master: pd.DataFrame, rets: pd.DataFrame) -> pd.DataFrame:
    """Full product performance table — saved to processed/."""
    ret_items = set(rets["order_item_id"])
    master_r  = master.copy()
    master_r["was_returned"] = master_r["order_item_id"].isin(ret_items).astype(int)

    perf = (master_r.groupby(["product_id","product_name","category_name",
                               "subcategory_name","season","product_status",
                               "is_high_return","is_stockout_prone"])
            .agg(
                total_revenue_inr   = ("line_total_inr",    "sum"),
                total_units         = ("quantity",          "sum"),
                total_orders        = ("order_item_id",     "count"),
                total_gross_profit  = ("gross_profit_inr",  "sum"),
                avg_discount_pct    = ("discount_pct",      "mean"),
                times_returned      = ("was_returned",      "sum"),
                avg_unit_price      = ("unit_price_inr",    "mean"),
            ).reset_index())

    perf["realized_margin_pct"] = (perf["total_gross_profit"] /
                                    perf["total_revenue_inr"] * 100).round(2)
    perf["return_rate_pct"]     = (perf["times_returned"] /
                                    perf["total_orders"] * 100).round(2)
    perf["revenue_rank"]        = perf["total_revenue_inr"].rank(ascending=False).astype(int)
    perf["margin_rank"]         = perf["realized_margin_pct"].rank(ascending=False).astype(int)

    perf = perf.sort_values("total_revenue_inr", ascending=False)
    out_path = os.path.join(PROC_DIR, "product_performance.csv")
    perf.to_csv(out_path, index=False)
    print(f"  ✓ Saved: data/processed/product_performance.csv  ({len(perf):,} products)")
    return perf


# ══════════════════════════════════════════════════════════════
# 14. REVENUE CONCENTRATION (PARETO)
# ══════════════════════════════════════════════════════════════

def plot_pareto(prod_perf: pd.DataFrame):
    """Pareto chart: cumulative revenue from top-N products."""
    sorted_prods = prod_perf.sort_values("total_revenue_inr", ascending=False).reset_index(drop=True)
    sorted_prods["cum_revenue"] = sorted_prods["total_revenue_inr"].cumsum()
    sorted_prods["cum_pct"]     = sorted_prods["cum_revenue"] / sorted_prods["total_revenue_inr"].sum() * 100
    sorted_prods["prod_pct"]    = (sorted_prods.index + 1) / len(sorted_prods) * 100

    # Find 80% threshold
    idx_80 = (sorted_prods["cum_pct"] >= 80).idxmax()
    pct_prods_80 = sorted_prods.loc[idx_80, "prod_pct"]

    fig, ax1 = plt.subplots(figsize=(11, 5))
    ax2 = ax1.twinx()

    ax1.bar(sorted_prods["prod_pct"], sorted_prods["total_revenue_inr"] / 1e6,
            width=0.22, color=PALETTE[1], alpha=0.6, edgecolor="none")
    ax2.plot(sorted_prods["prod_pct"], sorted_prods["cum_pct"],
             color=PALETTE[0], lw=2.5)
    ax2.axhline(80, color="#888", linestyle="--", lw=1.3, alpha=0.7)
    ax2.axvline(pct_prods_80, color="#888", linestyle="--", lw=1.3, alpha=0.7)
    ax2.annotate(f"Top {pct_prods_80:.0f}% of products\ngenerate 80% of revenue",
                 xy=(pct_prods_80, 80),
                 xytext=(pct_prods_80 + 8, 55),
                 fontsize=9, color=PALETTE[0],
                 arrowprops=dict(arrowstyle="->", color=PALETTE[0]))

    ax1.set_xlabel("Cumulative % of Products")
    ax1.set_ylabel("Revenue per Product (₹ Lakhs)", color=PALETTE[1])
    ax2.set_ylabel("Cumulative Revenue %", color=PALETTE[0])
    ax1.set_title("Product Revenue Concentration — Pareto Analysis")
    fig.tight_layout()
    save_fig(fig, "13_product_pareto.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 15. PRINT SUMMARY
# ══════════════════════════════════════════════════════════════

def print_summary(master: pd.DataFrame, prod_perf: pd.DataFrame):
    print("\n" + "="*60)
    print("  PRODUCT TREND ANALYSIS — KEY FINDINGS")
    print("="*60)

    # Top category
    top_cat = master.groupby("category_name")["line_total_inr"].sum().idxmax()
    top_cat_rev = master.groupby("category_name")["line_total_inr"].sum().max()
    print(f"\n  Top revenue category:    {top_cat} (₹{top_cat_rev/1e7:.2f} Cr)")

    # Highest margin category
    cat_margin = (master.groupby("category_name")
                  .apply(lambda x: x["gross_profit_inr"].sum()/x["line_total_inr"].sum()*100,
                         include_groups=False))
    best_margin_cat = cat_margin.idxmax()
    print(f"  Highest margin category: {best_margin_cat} ({cat_margin.max():.1f}%)")

    # Best single product
    best_prod = prod_perf.iloc[0]
    print(f"  Best selling product:    {best_prod['product_name']} "
          f"(₹{best_prod['total_revenue_inr']/1e6:.1f}L)")

    # Seasonality confirmation
    ss_peak  = master[master["season"]=="Spring-Summer"].groupby("month")["line_total_inr"].sum().idxmax()
    aw_peak  = master[master["season"]=="Autumn-Winter"].groupby("month")["line_total_inr"].sum().idxmax()
    print(f"  Spring-Summer peak month: {MONTH_ABBR[ss_peak]}")
    print(f"  Autumn-Winter peak month: {MONTH_ABBR[aw_peak]}")

    # Colour
    top_colour = master.groupby("colour")["line_total_inr"].sum().idxmax()
    print(f"  Top selling colour:      {top_colour}")

    # Size
    top_size_w = (master[master["category_name"]=="Women's Clothing"]
                  .groupby("size")["quantity"].sum().idxmax())
    top_size_m = (master[master["category_name"]=="Men's Clothing"]
                  .groupby("size")["quantity"].sum().idxmax())
    print(f"  Most sold size (Women's): {top_size_w}")
    print(f"  Most sold size (Men's):   {top_size_m}")

    print(f"\n  Figures: reports/figures/product_trends/  ({len(os.listdir(FIG_DIR))} files)")
    print("="*60)


# ══════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════

def main():
    print("\n" + "="*60)
    print("  ZARA INTELLIGENCE — Product Trend Analysis")
    print("="*60)

    print("\n[1] Loading data...")
    master, prods, rets = load_data()

    print("\n[2] Category revenue trend...")
    plot_category_revenue_trend(master)

    print("[3] YoY growth...")
    plot_yoy_growth(master)

    print("[4] Top/bottom products...")
    plot_top_bottom_products(master)

    print("[5] Sub-category revenue...")
    plot_subcategory_revenue(master)

    print("[6] Season vs calendar demand...")
    plot_season_vs_calendar(master)

    print("[7] Colour trends...")
    plot_colour_trends(master)

    print("[8] Size distribution...")
    plot_size_distribution(master)

    print("[9] Price-band analysis...")
    plot_price_bands(master, prods)

    print("[10] Product lifecycle...")
    plot_product_lifecycle(master, prods)

    print("[11] High-return products...")
    plot_high_return_products(master, rets)

    print("[12] Discount depth...")
    plot_discount_depth(master)

    print("[13] Quarterly heatmap...")
    plot_quarterly_category_heatmap(master)

    print("[14] Product performance table...")
    prod_perf = build_product_performance_table(master, rets)

    print("[15] Pareto chart...")
    plot_pareto(prod_perf)

    print_summary(master, prod_perf)
    return master, prod_perf


if __name__ == "__main__":
    main()
