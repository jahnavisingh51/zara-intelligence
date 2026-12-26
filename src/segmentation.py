"""
Zara Intelligence — Customer Segmentation Module
=================================================
Implements two complementary segmentation approaches:

  1. RFM Scoring        — Rule-based quintile scoring (R, F, M each 1–5)
                          Maps scores to named business segments.
  2. K-Means Clustering — Unsupervised ML on scaled RFM features.
                          Optimal k chosen via Elbow + Silhouette method.

Both are compared against the pre-assigned synthetic segments to validate
that the analytical methods recover the embedded patterns.

Outputs
-------
  data/processed/rfm_scores.csv         — per-customer RFM table
  data/processed/kmeans_segments.csv    — cluster assignments + profiles
  data/processed/segmentation_final.csv — merged result for Power BI
  reports/figures/segmentation/         — all charts
"""

import os
import sys
import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from eda_utils import set_style, save_fig, inr_fmt

set_style()

PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
FIG_DIR  = os.path.join(os.path.dirname(__file__), "..", "reports", "figures", "segmentation")
os.makedirs(FIG_DIR, exist_ok=True)

PALETTE = ["#1a1a1a", "#c9a84c", "#8b7355", "#d4c5a9", "#6b6b6b",
           "#e8dcc8", "#b5945a", "#4a4a4a"]
BG      = "#fafaf8"

ANALYSIS_DATE = pd.Timestamp("2024-12-31")


# ══════════════════════════════════════════════════════════════
# 1. LOAD & PREPARE
# ══════════════════════════════════════════════════════════════

def load_data() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(PROC_DIR, "customer_summary.csv"),
                     parse_dates=["first_order_date", "last_order_date"])
    # Customers who never ordered still appear — keep only those with ≥1 order
    df = df[df["total_orders"] >= 1].copy()
    df["recency_days"]   = (ANALYSIS_DATE - df["last_order_date"]).dt.days
    df["frequency"]      = df["total_orders"]
    df["monetary"]       = df["total_spend_inr"]
    print(f"  Customers with orders: {len(df):,}")
    return df


# ══════════════════════════════════════════════════════════════
# 2. RFM SCORING
# ══════════════════════════════════════════════════════════════

def compute_rfm_scores(df: pd.DataFrame) -> pd.DataFrame:
    """
    Assign quintile-based RFM scores (1–5).
    Recency:  lower days = better = score 5
    Frequency: higher = better = score 5
    Monetary:  higher = better = score 5
    """
    rfm = df[["customer_id","recency_days","frequency","monetary",
              "customer_segment","gender","age","city","tier",
              "membership_tier","channel_preference"]].copy()

    # Quintile scoring
    rfm["r_score"] = pd.qcut(rfm["recency_days"],  q=5, labels=[5,4,3,2,1]).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), q=5, labels=[1,2,3,4,5]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"),  q=5, labels=[1,2,3,4,5]).astype(int)

    rfm["rfm_score"]     = rfm["r_score"].astype(str) + rfm["f_score"].astype(str) + rfm["m_score"].astype(str)
    rfm["rfm_composite"] = (rfm["r_score"] + rfm["f_score"] + rfm["m_score"]) / 3

    # Map to business segment labels
    def label_segment(row):
        r, f, m = row["r_score"], row["f_score"], row["m_score"]
        if r >= 4 and f >= 4 and m >= 4:
            return "Champions"
        elif r >= 3 and f >= 3 and m >= 3:
            return "Loyal"
        elif r >= 3 and f >= 2:
            return "Potential"
        elif r >= 4 and f <= 2:
            return "New"
        elif r <= 2 and f >= 3:
            return "At Risk"
        else:
            return "Lost"

    rfm["rfm_segment"] = rfm.apply(label_segment, axis=1)

    print(f"\n  RFM Score Distribution:")
    print(f"  {'Segment':<14} {'Count':>6} {'%':>6}  {'Avg Recency':>12}  {'Avg Freq':>9}  {'Avg Spend':>12}")
    for seg, grp in rfm.groupby("rfm_segment"):
        pct = len(grp) / len(rfm) * 100
        print(f"  {seg:<14} {len(grp):>6} {pct:>5.1f}%  "
              f"{grp['recency_days'].mean():>11.0f}d  "
              f"{grp['frequency'].mean():>8.1f}  "
              f"₹{grp['monetary'].mean():>10,.0f}")
    return rfm


# ══════════════════════════════════════════════════════════════
# 3. K-MEANS CLUSTERING
# ══════════════════════════════════════════════════════════════

def find_optimal_k(X_scaled: np.ndarray, k_range=range(2, 11)) -> int:
    """Elbow + Silhouette method to find optimal number of clusters."""
    inertias, sil_scores = [], []
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        km.fit(X_scaled)
        inertias.append(km.inertia_)
        sil_scores.append(silhouette_score(X_scaled, km.labels_))

    # Plot elbow + silhouette
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    axes[0].plot(list(k_range), inertias, marker="o", color=PALETTE[1], lw=2)
    axes[0].set_title("Elbow Method — Within-Cluster Inertia")
    axes[0].set_xlabel("Number of Clusters (k)")
    axes[0].set_ylabel("Inertia")

    axes[1].plot(list(k_range), sil_scores, marker="s", color=PALETTE[0], lw=2)
    axes[1].set_title("Silhouette Score by k")
    axes[1].set_xlabel("Number of Clusters (k)")
    axes[1].set_ylabel("Silhouette Score")
    axes[1].set_ylim(0, 1)
    fig.tight_layout()
    save_fig(fig, "01_kmeans_elbow_silhouette.png", FIG_DIR)

    # Best k = highest silhouette score
    best_k = list(k_range)[np.argmax(sil_scores)]
    best_sil = max(sil_scores)
    print(f"\n  Optimal k = {best_k}  (silhouette score = {best_sil:.4f})")
    print(f"  Silhouette scores: {dict(zip(k_range, [round(s,4) for s in sil_scores]))}")
    return best_k


def run_kmeans(rfm: pd.DataFrame, k: int) -> pd.DataFrame:
    """Fit K-Means on RFM features, return df with cluster labels."""
    features = rfm[["recency_days", "frequency", "monetary"]].copy()

    # Log-transform monetary and frequency to reduce skew
    features["log_monetary"]  = np.log1p(features["monetary"])
    features["log_frequency"] = np.log1p(features["frequency"])
    features_scaled = features[["recency_days", "log_frequency", "log_monetary"]]

    scaler   = StandardScaler()
    X_scaled = scaler.fit_transform(features_scaled)

    km = KMeans(n_clusters=k, random_state=42, n_init=15)
    rfm["cluster"] = km.fit_predict(X_scaled)

    # Rank clusters by composite value (high monetary + frequency, low recency)
    cluster_profiles = (rfm.groupby("cluster")
                          .agg(avg_recency=("recency_days","mean"),
                               avg_frequency=("frequency","mean"),
                               avg_monetary=("monetary","mean"),
                               count=("customer_id","count"))
                          .reset_index())

    # Assign business-readable label to each cluster
    cluster_profiles["value_score"] = (
        - cluster_profiles["avg_recency"] / cluster_profiles["avg_recency"].max()
        + cluster_profiles["avg_frequency"] / cluster_profiles["avg_frequency"].max()
        + cluster_profiles["avg_monetary"] / cluster_profiles["avg_monetary"].max()
    )

    value_labels = {
        0: "High Value",
        1: "Mid Value",
        2: "Low Value",
        3: "New / Occasional",
        4: "Lapsed",
        5: "Dormant",
    }
    cluster_profiles_sorted = cluster_profiles.sort_values("value_score", ascending=False).reset_index(drop=True)
    cluster_profiles_sorted["cluster_label"] = [
        value_labels.get(i, f"Cluster {i}") for i in range(len(cluster_profiles_sorted))
    ]
    label_map = dict(zip(cluster_profiles_sorted["cluster"], cluster_profiles_sorted["cluster_label"]))
    rfm["cluster_label"] = rfm["cluster"].map(label_map)

    print(f"\n  K-Means Cluster Profiles (k={k}):")
    print(f"  {'Label':<20} {'Count':>6} {'Avg Recency':>13} {'Avg Freq':>10} {'Avg Monetary':>14}")
    for _, row in cluster_profiles_sorted.iterrows():
        lbl = label_map[row["cluster"]]
        print(f"  {lbl:<20} {int(row['count']):>6} "
              f"{row['avg_recency']:>12.0f}d "
              f"{row['avg_frequency']:>9.1f} "
              f"₹{row['avg_monetary']:>12,.0f}")

    return rfm, X_scaled, scaler, cluster_profiles_sorted


# ══════════════════════════════════════════════════════════════
# 4. VISUALISATIONS
# ══════════════════════════════════════════════════════════════

def plot_rfm_distributions(rfm: pd.DataFrame):
    """3-panel: Recency, Frequency, Monetary distributions."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    specs = [
        ("recency_days",  "Recency (Days Since Last Order)", PALETTE[0]),
        ("frequency",     "Frequency (Total Orders)",         PALETTE[1]),
        ("monetary",      "Monetary (Total Spend ₹)",         PALETTE[2]),
    ]
    for ax, (col, title, color) in zip(axes, specs):
        ax.hist(rfm[col], bins=40, color=color, edgecolor="white", alpha=0.85)
        ax.axvline(rfm[col].mean(),   color="#333", linestyle="--", lw=1.3,
                   label=f"Mean {rfm[col].mean():.0f}")
        ax.axvline(rfm[col].median(), color="#888", linestyle=":",  lw=1.3,
                   label=f"Median {rfm[col].median():.0f}")
        ax.set_title(title)
        ax.legend(fontsize=9)
        if col == "monetary":
            ax.xaxis.set_major_formatter(mticker.FuncFormatter(inr_fmt))
    fig.suptitle("RFM Feature Distributions", fontsize=14, fontweight="bold", y=1.01)
    fig.tight_layout()
    save_fig(fig, "02_rfm_distributions.png", FIG_DIR)


def plot_rfm_heatmap(rfm: pd.DataFrame):
    """F vs R heatmap coloured by average monetary value."""
    pivot = rfm.pivot_table(index="f_score", columns="r_score",
                             values="monetary", aggfunc="mean") / 1000  # in thousands
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlOrBr",
                linewidths=0.5, linecolor="white", ax=ax,
                cbar_kws={"label": "Avg Spend (₹ 000s)"})
    ax.set_title("RFM Heatmap — Avg Monetary Value by R×F Score")
    ax.set_xlabel("Recency Score (5=Most Recent)")
    ax.set_ylabel("Frequency Score (5=Most Frequent)")
    fig.tight_layout()
    save_fig(fig, "03_rfm_heatmap.png", FIG_DIR)


def plot_segment_profiles(rfm: pd.DataFrame, seg_col: str, title_prefix: str, fname: str):
    """Radar/bar profiles for each segment on R, F, M averages."""
    seg_means = (rfm.groupby(seg_col)[["r_score","f_score","m_score","monetary","frequency","recency_days"]]
                 .mean().reset_index())
    seg_counts = rfm[seg_col].value_counts()

    fig, axes = plt.subplots(1, 3, figsize=(15, 4))
    metrics = [
        ("recency_days",  "Avg Recency (days)", True),   # lower is better
        ("frequency",     "Avg Frequency (orders)", False),
        ("monetary",      "Avg Spend (₹)", False),
    ]
    for ax, (metric, label, invert) in zip(axes, metrics):
        vals = seg_means.set_index(seg_col)[metric].sort_values(ascending=invert)
        colors = [PALETTE[i % len(PALETTE)] for i in range(len(vals))]
        bars = ax.barh(vals.index, vals.values, color=colors, edgecolor="white", height=0.6)
        ax.set_title(label)
        if metric == "monetary":
            ax.xaxis.set_major_formatter(mticker.FuncFormatter(inr_fmt))
        for bar, val in zip(bars, vals.values):
            fmt = f"{val:.0f}d" if metric=="recency_days" else (f"₹{val:,.0f}" if metric=="monetary" else f"{val:.1f}")
            ax.text(val * 1.01, bar.get_y() + bar.get_height()/2,
                    fmt, va="center", fontsize=9, color="#333")
    fig.suptitle(f"{title_prefix} — Segment Profiles", fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, fname, FIG_DIR)


def plot_segment_revenue_share(rfm: pd.DataFrame, seg_col: str, fname: str, title: str):
    """Revenue share pie + count bar side by side."""
    seg_data = rfm.groupby(seg_col).agg(
        revenue=("monetary","sum"),
        count=("customer_id","count")
    ).reset_index()

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    # Pie — revenue share
    wedges, texts, autotexts = axes[0].pie(
        seg_data["revenue"], labels=seg_data[seg_col],
        autopct="%1.1f%%", colors=PALETTE[:len(seg_data)],
        startangle=120, wedgeprops={"edgecolor":"white","linewidth":1.5})
    for t in autotexts:
        t.set_fontsize(9)
    axes[0].set_title("Revenue Share by Segment")

    # Bar — customer count
    axes[1].bar(seg_data[seg_col], seg_data["count"],
                color=PALETTE[:len(seg_data)], edgecolor="white", width=0.6)
    axes[1].set_title("Customer Count by Segment")
    axes[1].set_ylabel("Customers")
    for i, (_, row) in enumerate(seg_data.iterrows()):
        axes[1].text(i, row["count"] + 10, str(int(row["count"])),
                     ha="center", fontsize=10, color="#333")
    plt.setp(axes[1].get_xticklabels(), rotation=25, ha="right")

    fig.suptitle(title, fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, fname, FIG_DIR)


def plot_pca_clusters(rfm: pd.DataFrame, X_scaled: np.ndarray):
    """2D PCA scatter coloured by cluster label."""
    pca   = PCA(n_components=2, random_state=42)
    comps = pca.fit_transform(X_scaled)
    rfm["pca1"] = comps[:, 0]
    rfm["pca2"] = comps[:, 1]

    labels  = rfm["cluster_label"].unique()
    fig, ax = plt.subplots(figsize=(10, 7))
    for i, lbl in enumerate(sorted(labels)):
        mask = rfm["cluster_label"] == lbl
        ax.scatter(rfm.loc[mask,"pca1"], rfm.loc[mask,"pca2"],
                   label=lbl, color=PALETTE[i % len(PALETTE)],
                   alpha=0.55, s=18, edgecolors="none")
    ax.set_title(f"K-Means Clusters — PCA Projection (2D)\n"
                 f"Variance explained: {pca.explained_variance_ratio_.sum()*100:.1f}%")
    ax.set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0]*100:.1f}% variance)")
    ax.set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1]*100:.1f}% variance)")
    ax.legend(title="Cluster", markerscale=2.5, fontsize=9)
    fig.tight_layout()
    save_fig(fig, "07_pca_cluster_scatter.png", FIG_DIR)
    return rfm


def plot_rfm_vs_kmeans_comparison(rfm: pd.DataFrame):
    """Crosstab heatmap: RFM segment vs K-Means cluster."""
    ct = pd.crosstab(rfm["rfm_segment"], rfm["cluster_label"])
    ct_pct = ct.div(ct.sum(axis=1), axis=0) * 100

    fig, ax = plt.subplots(figsize=(10, 5))
    sns.heatmap(ct_pct, annot=True, fmt=".0f", cmap="YlOrBr",
                linewidths=0.5, linecolor="white", ax=ax,
                cbar_kws={"label":"% of RFM Segment"})
    ax.set_title("Segment Agreement — RFM Scoring vs K-Means Clustering\n(% of each RFM segment landing in each K-Means cluster)")
    ax.set_xlabel("K-Means Cluster")
    ax.set_ylabel("RFM Segment")
    fig.tight_layout()
    save_fig(fig, "08_rfm_vs_kmeans_heatmap.png", FIG_DIR)


def plot_clv_by_segment(rfm: pd.DataFrame):
    """Box plot of spend distribution per segment."""
    seg_order = ["Champions","Loyal","Potential","New","At Risk","Lost"]
    fig, ax   = plt.subplots(figsize=(11, 5))
    data      = [rfm[rfm["rfm_segment"]==seg]["monetary"].values for seg in seg_order]
    bp = ax.boxplot(data, patch_artist=True, tick_labels=seg_order,
                    medianprops={"color":"white","linewidth":2})
    for patch, color in zip(bp["boxes"], PALETTE):
        patch.set_facecolor(color)
        patch.set_alpha(0.75)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(inr_fmt))
    ax.set_title("Customer Lifetime Value Distribution by RFM Segment")
    ax.set_ylabel("Total Spend (3 Years)")
    fig.tight_layout()
    save_fig(fig, "09_clv_by_segment_boxplot.png", FIG_DIR)


def plot_cohort_retention(df_raw: pd.DataFrame):
    """
    Monthly cohort retention heatmap.
    Cohort = month of first order. Retention = % still ordering in month N.
    """
    df = df_raw[["customer_id","first_order_date","last_order_date","total_orders"]].copy()
    df["cohort_month"] = pd.to_datetime(df["first_order_date"]).dt.to_period("Q").astype(str)

    cohort_counts = df.groupby("cohort_month")["customer_id"].count()
    cohort_repeat = df[df["total_orders"] >= 2].groupby("cohort_month")["customer_id"].count()
    cohort_df = pd.DataFrame({"total": cohort_counts, "repeat": cohort_repeat}).fillna(0)
    cohort_df["retention_pct"] = cohort_df["repeat"] / cohort_df["total"] * 100

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(cohort_df.index, cohort_df["retention_pct"],
           color=PALETTE[1], edgecolor="white", width=0.7)
    ax.set_title("Repeat Purchase Rate by Acquisition Quarter\n(% of cohort who placed ≥2 orders)")
    ax.set_ylabel("Repeat Purchase Rate %")
    ax.set_xlabel("Acquisition Quarter")
    ax.set_ylim(0, 100)
    for i, (idx, row) in enumerate(cohort_df.iterrows()):
        ax.text(i, row["retention_pct"] + 1, f"{row['retention_pct']:.0f}%",
                ha="center", fontsize=9, color="#333")
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
    fig.tight_layout()
    save_fig(fig, "10_cohort_retention.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 5. MAIN
# ══════════════════════════════════════════════════════════════

def main():
    print("\n" + "="*60)
    print("  ZARA INTELLIGENCE — Customer Segmentation")
    print("  RFM Scoring + K-Means Clustering")
    print("="*60)

    # Load
    print("\n[1] Loading customer data...")
    df = load_data()

    # RFM scores
    print("\n[2] Computing RFM scores...")
    rfm = compute_rfm_scores(df)
    rfm.to_csv(os.path.join(PROC_DIR, "rfm_scores.csv"), index=False)
    print(f"  ✓ Saved: data/processed/rfm_scores.csv")

    # Charts: RFM distributions
    print("\n[3] Generating RFM visualisations...")
    plot_rfm_distributions(rfm)
    plot_rfm_heatmap(rfm)
    plot_segment_profiles(rfm, "rfm_segment", "RFM", "04_rfm_segment_profiles.png")
    plot_segment_revenue_share(rfm, "rfm_segment", "05_rfm_revenue_share.png",
                                "RFM Segments — Revenue & Customer Share")
    plot_clv_by_segment(rfm)

    # Find optimal k
    print("\n[4] Finding optimal K-Means clusters...")
    features = rfm[["recency_days","frequency","monetary"]].copy()
    features["log_monetary"]  = np.log1p(features["monetary"])
    features["log_frequency"] = np.log1p(features["frequency"])
    X_scaled = StandardScaler().fit_transform(
        features[["recency_days","log_frequency","log_monetary"]])
    best_k = find_optimal_k(X_scaled)

    # Run K-Means
    print(f"\n[5] Running K-Means with k={best_k}...")
    rfm, X_scaled_final, scaler, cluster_profiles = run_kmeans(rfm, best_k)
    rfm.to_csv(os.path.join(PROC_DIR, "kmeans_segments.csv"), index=False)
    print(f"  ✓ Saved: data/processed/kmeans_segments.csv")

    # More charts
    print("\n[6] Generating K-Means visualisations...")
    plot_segment_profiles(rfm, "cluster_label", "K-Means", "06_kmeans_segment_profiles.png")
    rfm = plot_pca_clusters(rfm, X_scaled_final)
    plot_rfm_vs_kmeans_comparison(rfm)

    # Cohort retention
    print("\n[7] Cohort retention analysis...")
    plot_cohort_retention(df)

    # Final merged output
    print("\n[8] Building final segmentation dataset...")
    final = rfm[[
        "customer_id","recency_days","frequency","monetary",
        "r_score","f_score","m_score","rfm_composite","rfm_segment",
        "cluster","cluster_label",
        "customer_segment","gender","age","city","tier",
        "membership_tier","channel_preference"
    ]].copy()
    final.to_csv(os.path.join(PROC_DIR, "segmentation_final.csv"), index=False)
    print(f"  ✓ Saved: data/processed/segmentation_final.csv  ({len(final):,} rows)")

    # Summary
    print("\n" + "="*60)
    print("  SEGMENTATION SUMMARY")
    print("="*60)
    total_rev = rfm["monetary"].sum()
    for seg, grp in rfm.groupby("rfm_segment"):
        rev_share = grp["monetary"].sum() / total_rev * 100
        print(f"  {seg:<14}  {len(grp):>5} customers  "
              f"₹{grp['monetary'].mean():>8,.0f} avg spend  "
              f"{rev_share:>5.1f}% of revenue")

    print(f"\n  Figures: reports/figures/segmentation/  ({len(os.listdir(FIG_DIR))} files)")
    print("="*60)

    return rfm


if __name__ == "__main__":
    main()
