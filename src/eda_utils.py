"""
Zara Intelligence — EDA Utility Functions
==========================================
Reusable helpers for data quality checks, plotting and statistical
summaries. Imported by the EDA and analysis scripts.
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from scipy import stats

# ── Plot style ────────────────────────────────────────────────
PALETTE   = ["#1a1a1a", "#c9a84c", "#8b7355", "#d4c5a9", "#6b6b6b", "#e8dcc8"]
BG_COLOR  = "#fafaf8"
GRID_COLOR = "#e5e0d8"

def set_style():
    """Apply the Zara Intelligence house style to all matplotlib figures."""
    plt.rcParams.update({
        "figure.facecolor":   BG_COLOR,
        "axes.facecolor":     BG_COLOR,
        "axes.edgecolor":     "#cccccc",
        "axes.grid":          True,
        "grid.color":         GRID_COLOR,
        "grid.linewidth":     0.6,
        "axes.spines.top":    False,
        "axes.spines.right":  False,
        "font.family":        "sans-serif",
        "font.size":          11,
        "axes.titlesize":     13,
        "axes.titleweight":   "bold",
        "axes.labelsize":     11,
        "xtick.labelsize":    10,
        "ytick.labelsize":    10,
        "legend.fontsize":    10,
        "figure.dpi":         120,
    })

set_style()


# ── Data quality ──────────────────────────────────────────────

def data_quality_report(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """
    Returns a DataFrame with per-column data quality stats:
    dtype, null count, null%, unique count, min, max, sample values.
    """
    rows = []
    for col in df.columns:
        series = df[col]
        null_n  = series.isnull().sum()
        unique  = series.nunique()
        rows.append({
            "column":     col,
            "dtype":      str(series.dtype),
            "null_count": null_n,
            "null_pct":   round(null_n / len(df) * 100, 2),
            "unique":     unique,
            "min":        series.min() if series.dtype != object else None,
            "max":        series.max() if series.dtype != object else None,
            "sample":     str(series.dropna().iloc[0]) if len(series.dropna()) > 0 else "—",
        })
    report = pd.DataFrame(rows)
    print(f"\n  Data Quality Report — {name}  ({len(df):,} rows × {len(df.columns)} cols)")
    print(f"  {'Column':<28} {'Dtype':<12} {'Nulls':>6} {'Null%':>6} {'Unique':>8}")
    print(f"  {'-'*65}")
    for _, r in report.iterrows():
        flag = " ⚠" if r["null_pct"] > 0 else ""
        print(f"  {r['column']:<28} {r['dtype']:<12} {r['null_count']:>6} {r['null_pct']:>5.1f}% {r['unique']:>8}{flag}")
    return report


def check_duplicates(df: pd.DataFrame, key_col: str, name: str) -> int:
    """Check and report duplicates on a key column."""
    dupes = df[key_col].duplicated().sum()
    status = "✓ No duplicates" if dupes == 0 else f"⚠ {dupes} duplicates found"
    print(f"  Duplicate check [{name}.{key_col}]: {status}")
    return dupes


def detect_outliers_iqr(series: pd.Series, label: str = "") -> dict:
    """
    IQR-based outlier detection. Returns dict with bounds and outlier count.
    Does NOT remove — reports for analyst decision.
    """
    q1, q3  = series.quantile(0.25), series.quantile(0.75)
    iqr     = q3 - q1
    lo, hi  = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outliers = series[(series < lo) | (series > hi)]
    print(f"  Outlier check [{label}]: "
          f"IQR bounds [{lo:,.0f} – {hi:,.0f}], "
          f"{len(outliers)} outliers ({len(outliers)/len(series)*100:.1f}%)")
    return {"lower": lo, "upper": hi, "count": len(outliers), "pct": len(outliers)/len(series)*100}


# ── Formatting helpers ────────────────────────────────────────

def inr_fmt(x, _=None):
    """Format axis ticks as ₹ Cr / ₹ L / ₹ K."""
    if abs(x) >= 1e7:
        return f"₹{x/1e7:.1f}Cr"
    elif abs(x) >= 1e5:
        return f"₹{x/1e5:.0f}L"
    elif abs(x) >= 1e3:
        return f"₹{x/1e3:.0f}K"
    return f"₹{x:.0f}"


def save_fig(fig, filename: str, output_dir: str):
    """Save a figure to output_dir with tight layout."""
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, filename)
    fig.savefig(path, bbox_inches="tight", facecolor=BG_COLOR)
    plt.close(fig)
    print(f"  ✓ Saved: {filename}")


# ── Statistical helpers ───────────────────────────────────────

def correlation_significance(x: pd.Series, y: pd.Series) -> dict:
    """Pearson r with p-value."""
    mask = x.notna() & y.notna()
    r, p = stats.pearsonr(x[mask], y[mask])
    return {"r": round(r, 4), "p": round(p, 6), "significant": p < 0.05}


def growth_rate(series: pd.Series) -> pd.Series:
    """Period-over-period % growth."""
    return series.pct_change() * 100
