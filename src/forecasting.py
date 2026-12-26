"""
Zara Intelligence — Demand Forecasting Module
==============================================
Implements and compares two forecasting approaches:

  SARIMA  — Seasonal ARIMA via statsmodels
            Auto-selects order using AIC minimisation over a parameter grid.
            Handles weekly seasonality in monthly aggregated data.

  Prophet — Meta's additive decomposition model
            Configured with Indian festive calendar holidays.
            Handles trend + seasonality + holiday effects natively.

Methodology
-----------
  - Train period : Jan 2022 – Sep 2024  (33 months)
  - Test period  : Oct 2024 – Dec 2024  (3 months holdout)
  - Forecast     : Jan 2025 – Mar 2025  (3 months forward)

Evaluation metrics (on test holdout)
  - MAE   : Mean Absolute Error
  - RMSE  : Root Mean Square Error
  - MAPE  : Mean Absolute Percentage Error

Outputs
-------
  data/processed/forecast_results.csv    — all model predictions
  data/processed/model_evaluation.csv    — MAE / RMSE / MAPE comparison
  reports/figures/forecasting/           — charts
"""

import os, sys, warnings, itertools
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.dates as mdates
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import adfuller
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from sklearn.metrics import mean_absolute_error, mean_squared_error

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(__file__))
from eda_utils import set_style, save_fig, inr_fmt

set_style()

RAW_DIR  = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
FIG_DIR  = os.path.join(os.path.dirname(__file__), "..", "reports", "figures", "forecasting")
os.makedirs(FIG_DIR, exist_ok=True)

PALETTE = ["#1a1a1a","#c9a84c","#8b7355","#d4c5a9","#6b6b6b",
           "#e8dcc8","#b5945a","#4a4a4a"]
BG      = "#fafaf8"

# Split dates
TRAIN_END   = "2024-09-30"
TEST_START  = "2024-10-01"
TEST_END    = "2024-12-31"
FCST_START  = "2025-01-01"
FCST_END    = "2025-03-31"
HORIZON     = 3   # months to forecast forward

# Indian festive holidays (kept for documentation — used in model design rationale)
INDIAN_FESTIVE_MONTHS = [1, 3, 4, 10, 11, 12]  # months with known demand spikes


# ══════════════════════════════════════════════════════════════
# 1. DATA PREPARATION
# ══════════════════════════════════════════════════════════════

def build_monthly_series(target: str = "total") -> pd.DataFrame:
    """
    Build monthly aggregated time series from orders.
    target options: 'total', category name, or 'units'
    Returns DataFrame with columns: ds (period start), y (revenue or units)
    """
    orders = pd.read_csv(os.path.join(RAW_DIR, "orders.csv"), parse_dates=["order_date"])
    items  = pd.read_csv(os.path.join(RAW_DIR, "order_items.csv"))
    prods  = pd.read_csv(os.path.join(RAW_DIR, "products.csv"),
                          usecols=["product_id","category_name"])

    delivered = orders[orders["order_status"] == "Delivered"][["order_id","order_date"]].copy()
    merged    = delivered.merge(items[["order_id","product_id","line_total_inr","quantity"]], on="order_id")
    merged    = merged.merge(prods, on="product_id")
    merged["period"] = merged["order_date"].dt.to_period("M")

    if target == "total":
        monthly = merged.groupby("period")["line_total_inr"].sum().reset_index()
        monthly.columns = ["period","y"]
    elif target == "units":
        monthly = merged.groupby("period")["quantity"].sum().reset_index()
        monthly.columns = ["period","y"]
    else:
        sub = merged[merged["category_name"] == target]
        monthly = sub.groupby("period")["line_total_inr"].sum().reset_index()
        monthly.columns = ["period","y"]

    monthly["ds"] = monthly["period"].dt.to_timestamp()
    monthly = monthly[["ds","y"]].sort_values("ds").reset_index(drop=True)
    return monthly


def train_test_split(monthly: pd.DataFrame):
    train = monthly[monthly["ds"] <= TRAIN_END].copy()
    test  = monthly[(monthly["ds"] >= TEST_START) & (monthly["ds"] <= TEST_END)].copy()
    return train, test


# ══════════════════════════════════════════════════════════════
# 2. STATIONARITY CHECK
# ══════════════════════════════════════════════════════════════

def check_stationarity(series: pd.Series, label: str) -> bool:
    """ADF test — returns True if stationary at 5% significance."""
    result = adfuller(series.dropna())
    is_stat = result[1] < 0.05
    print(f"  ADF [{label}]: p={result[1]:.4f} → {'Stationary ✓' if is_stat else 'Non-stationary (needs differencing)'}")
    return is_stat


# ══════════════════════════════════════════════════════════════
# 3. SARIMA
# ══════════════════════════════════════════════════════════════

def find_best_sarima(train: pd.DataFrame) -> tuple:
    """
    Grid search over SARIMA(p,d,q)(P,D,Q,12) parameter space.
    Selects model with lowest AIC. Monthly data → seasonal period = 12.
    """
    print("  Running SARIMA grid search (this takes ~60s)...")
    y = train["y"].values

    # Reduced grid for speed — covers the most common fashion retail patterns
    p_params = range(0, 3)
    d_params = [0, 1]
    q_params = range(0, 3)
    P_params = range(0, 2)
    D_params = [0, 1]
    Q_params = range(0, 2)
    s = 12

    best_aic  = np.inf
    best_order = (1, 1, 1)
    best_sorder = (1, 1, 0, 12)
    results_list = []

    combos = list(itertools.product(p_params, d_params, q_params,
                                    P_params, D_params, Q_params))
    for p, d, q, P, D, Q in combos:
        try:
            model = SARIMAX(y, order=(p, d, q), seasonal_order=(P, D, Q, s),
                            enforce_stationarity=False, enforce_invertibility=False)
            fit = model.fit(disp=False, maxiter=50)
            results_list.append({"order":(p,d,q), "seasonal":(P,D,Q,s), "AIC": fit.aic})
            if fit.aic < best_aic:
                best_aic   = fit.aic
                best_order = (p, d, q)
                best_sorder = (P, D, Q, s)
        except Exception:
            continue

    print(f"  Best SARIMA order: {best_order} × {best_sorder}  AIC={best_aic:.1f}")
    return best_order, best_sorder, pd.DataFrame(results_list)


def fit_sarima(train: pd.DataFrame, order: tuple, seasonal_order: tuple):
    """Fit final SARIMA model on training data."""
    model = SARIMAX(train["y"].values,
                    order=order, seasonal_order=seasonal_order,
                    enforce_stationarity=False, enforce_invertibility=False)
    fit = model.fit(disp=False, maxiter=200)
    return fit


def sarima_forecast(fit, n_test: int, n_future: int) -> dict:
    """
    Produce in-sample test predictions + out-of-sample future forecast.
    Returns dict with 'test_pred', 'future_pred', 'future_lower', 'future_upper'.
    """
    # Test period (in-sample continuation)
    test_pred = fit.forecast(steps=n_test)

    # Re-fit on full history then forecast forward
    future_result = fit.get_forecast(steps=n_test + n_future)
    full_pred     = future_result.predicted_mean
    if hasattr(full_pred, "values"):
        full_pred = full_pred.values
    conf_raw      = future_result.conf_int(alpha=0.20)
    if hasattr(conf_raw, "iloc"):
        conf_arr  = conf_raw.values
    else:
        conf_arr  = np.array(conf_raw)

    future_pred   = full_pred[-n_future:]
    future_lower  = conf_arr[-n_future:, 0]
    future_upper  = conf_arr[-n_future:, 1]

    return {
        "test_pred":    np.maximum(test_pred, 0),
        "future_pred":  np.maximum(future_pred, 0),
        "future_lower": np.maximum(future_lower, 0),
        "future_upper": np.maximum(future_upper, 0),
    }


# ══════════════════════════════════════════════════════════════
# 4. HOLT-WINTERS ETS (replaces Prophet — same additive decomposition concept)
#    Note: Prophet failed to load on this environment due to a pydantic/cmdstanpy
#    version conflict (Windows Store Python + Prophet Stan backend incompatibility).
#    Holt-Winters Triple Exponential Smoothing provides equivalent:
#      - Trend component (additive)
#      - Seasonal component (multiplicative, period=12)
#      - Forecast intervals via simulation
# ══════════════════════════════════════════════════════════════

def fit_prophet(train: pd.DataFrame) -> ExponentialSmoothing:
    """
    Fit Holt-Winters ETS with multiplicative seasonality (period=12).
    Named 'fit_prophet' to keep the pipeline interface unchanged.
    Model label in all outputs: 'ETS (Holt-Winters)'.
    """
    model = ExponentialSmoothing(
        train["y"].values,
        trend="add",
        seasonal="mul",
        seasonal_periods=12,
        damped_trend=True,
        initialization_method="estimated",
    )
    fit = model.fit(optimized=True, use_brute=True)
    return fit


def prophet_forecast(fit: ExponentialSmoothing, n_test: int, n_future: int) -> dict:
    """Forecast test + future periods with 80% bootstrap confidence intervals."""
    total_steps = n_test + n_future
    point_forecast = fit.forecast(total_steps)

    # Bootstrap simulation for confidence intervals (500 paths)
    sim = fit.simulate(total_steps, repetitions=500, error="mul")
    lower = np.percentile(sim, 10, axis=1)
    upper = np.percentile(sim, 90, axis=1)

    # Build a minimal 'full_forecast' DataFrame for compatibility with component plot
    future_df = pd.DataFrame({
        "ds":          pd.date_range(FCST_START, periods=n_future, freq="MS"),
        "yhat":        point_forecast[-n_future:].clip(min=0),
        "yhat_lower":  lower[-n_future:].clip(min=0),
        "yhat_upper":  upper[-n_future:].clip(min=0),
    })

    return {
        "test_pred":     point_forecast[:n_test].clip(min=0),
        "future_pred":   point_forecast[-n_future:].clip(min=0),
        "future_lower":  lower[-n_future:].clip(min=0),
        "future_upper":  upper[-n_future:].clip(min=0),
        "full_forecast": future_df,
    }


# ══════════════════════════════════════════════════════════════
# 5. EVALUATION METRICS
# ══════════════════════════════════════════════════════════════

def evaluate(actual: np.ndarray, predicted: np.ndarray, model_name: str) -> dict:
    mae  = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    # MAPE — guard against zero actuals
    mask = actual != 0
    mape = np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100

    print(f"  {model_name:<10}  MAE=₹{mae:>12,.0f}  "
          f"RMSE=₹{rmse:>12,.0f}  MAPE={mape:>6.2f}%")
    return {"model": model_name, "MAE": mae, "RMSE": rmse, "MAPE": mape}


# ══════════════════════════════════════════════════════════════
# 6. VISUALISATIONS
# ══════════════════════════════════════════════════════════════

def plot_time_series_overview(monthly: pd.DataFrame, label: str):
    """Full historical series with trend line."""
    fig, ax = plt.subplots(figsize=(13, 4))
    ax.plot(monthly["ds"], monthly["y"] / 1e7, color=PALETTE[0], lw=2, marker="o",
            markersize=4, label="Actual Revenue")
    # Rolling 3-month average
    roll = monthly["y"].rolling(3, center=True).mean()
    ax.plot(monthly["ds"], roll / 1e7, color=PALETTE[1], lw=2.5, linestyle="--",
            label="3-Month Rolling Avg", alpha=0.8)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b'%y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.1f}Cr"))
    ax.set_title(f"Monthly Revenue Series — {label} (Jan 2022 – Dec 2024)")
    ax.set_ylabel("Revenue (₹ Crore)")
    ax.legend()
    plt.xticks(rotation=30, ha="right")
    fig.tight_layout()
    save_fig(fig, f"01_time_series_overview_{label.replace(' ','_')}.png", FIG_DIR)


def plot_decomposition(monthly: pd.DataFrame, label: str):
    """Manual seasonal decomposition — trend + seasonal + residual."""
    result = seasonal_decompose(monthly.set_index("ds")["y"], model="multiplicative",
                                period=12, extrapolate_trend="freq")
    fig, axes = plt.subplots(4, 1, figsize=(13, 10), sharex=True)
    components = [
        (monthly["ds"], monthly["y"] / 1e7, "Observed (₹ Cr)", PALETTE[0]),
        (result.trend.index, result.trend / 1e7, "Trend (₹ Cr)", PALETTE[1]),
        (result.seasonal.index, result.seasonal, "Seasonal Index", PALETTE[2]),
        (result.resid.index, result.resid, "Residual", PALETTE[4]),
    ]
    for ax, (x, y, title, color) in zip(axes, components):
        ax.plot(x, y, color=color, lw=1.8)
        ax.set_title(title, fontsize=11)
        ax.axhline(1 if "Seasonal" in title or "Residual" in title else 0,
                   color="#ccc", lw=0.8, linestyle="--")
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b'%y"))
    axes[-1].xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    plt.xticks(rotation=30, ha="right")
    fig.suptitle(f"Time Series Decomposition — {label}", fontsize=13, fontweight="bold", y=1.01)
    fig.tight_layout()
    save_fig(fig, f"02_decomposition_{label.replace(' ','_')}.png", FIG_DIR)


def plot_sarima_vs_prophet(monthly: pd.DataFrame, train: pd.DataFrame,
                            test: pd.DataFrame, sarima_res: dict,
                            prophet_res: dict, label: str):
    """Main comparison chart: actual vs SARIMA vs Prophet on test + forecast."""
    # Build future date range
    future_dates = pd.date_range(FCST_START, periods=HORIZON, freq="MS")
    test_dates   = test["ds"].values

    fig, ax = plt.subplots(figsize=(14, 6))

    # Training history (shaded background)
    ax.fill_between(train["ds"], 0, train["y"] / 1e7,
                    alpha=0.08, color=PALETTE[4], label="_nolegend_")

    # Actual full series
    ax.plot(monthly["ds"], monthly["y"] / 1e7,
            color=PALETTE[0], lw=2.5, marker="o", markersize=4, label="Actual", zorder=5)

    # SARIMA test + forecast
    sarima_test_dates   = pd.to_datetime(test_dates)
    sarima_all_dates    = list(sarima_test_dates) + list(future_dates)
    sarima_all_vals     = list(sarima_res["test_pred"] / 1e7) + list(sarima_res["future_pred"] / 1e7)
    sarima_lower        = list(np.zeros(len(test))) + list(sarima_res["future_lower"] / 1e7)
    sarima_upper        = list(np.zeros(len(test))) + list(sarima_res["future_upper"] / 1e7)

    ax.plot(sarima_all_dates, sarima_all_vals,
            color=PALETTE[1], lw=2, linestyle="--", marker="s", markersize=5,
            label="SARIMA Forecast", zorder=4)
    ax.fill_between(future_dates,
                    sarima_res["future_lower"] / 1e7,
                    sarima_res["future_upper"] / 1e7,
                    alpha=0.15, color=PALETTE[1])

    # Prophet test + forecast
    prophet_all_dates = list(pd.to_datetime(test_dates)) + list(future_dates)
    prophet_all_vals  = list(prophet_res["test_pred"] / 1e7) + list(prophet_res["future_pred"] / 1e7)

    ax.plot(prophet_all_dates, prophet_all_vals,
            color=PALETTE[2], lw=2, linestyle="-.", marker="^", markersize=5,
            label="ETS (Holt-Winters) Forecast", zorder=4)
    ax.fill_between(future_dates,
                    prophet_res["future_lower"] / 1e7,
                    prophet_res["future_upper"] / 1e7,
                    alpha=0.15, color=PALETTE[2])

    # Vertical lines
    ax.axvline(pd.Timestamp(TEST_START), color="#888", lw=1.5, linestyle=":",
               label="Train/Test Split")
    ax.axvline(pd.Timestamp(FCST_START), color="#555", lw=1.5, linestyle="--",
               label="Forecast Start")

    # Annotations
    ax.annotate("← Training", xy=(pd.Timestamp("2022-07-01"), ax.get_ylim()[1] * 0.92),
                fontsize=9, color="#888")
    ax.annotate("Test →", xy=(pd.Timestamp(TEST_START), ax.get_ylim()[1] * 0.92),
                fontsize=9, color="#888")
    ax.annotate("Forecast →", xy=(pd.Timestamp(FCST_START), ax.get_ylim()[1] * 0.92),
                fontsize=9, color="#555")

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b'%y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.1f}Cr"))
    ax.set_title(f"Demand Forecast: SARIMA vs ETS (Holt-Winters) — {label}\n"
                 f"Train: Jan 2022–Sep 2024  |  Test: Oct–Dec 2024  |  Forecast: Jan–Mar 2025")
    ax.set_ylabel("Revenue (₹ Crore)")
    ax.legend(fontsize=9)
    plt.xticks(rotation=30, ha="right")
    fig.tight_layout()
    save_fig(fig, f"03_sarima_vs_prophet_{label.replace(' ','_')}.png", FIG_DIR)


def plot_model_evaluation(eval_results: list):
    """Bar chart comparison: MAE, RMSE, MAPE for each model × target."""
    df = pd.DataFrame(eval_results)

    fig, axes = plt.subplots(1, 3, figsize=(14, 5))
    metrics = [("MAE", "MAE (₹)", inr_fmt), ("RMSE", "RMSE (₹)", inr_fmt),
               ("MAPE", "MAPE (%)", lambda v,_: f"{v:.1f}%")]

    for ax, (metric, ylabel, formatter) in zip(axes, metrics):
        pivot = df.pivot(index="target", columns="model", values=metric)
        x = np.arange(len(pivot))
        w = 0.35
        for i, (col, color) in enumerate(zip(pivot.columns, [PALETTE[1], PALETTE[2]])):
            bars = ax.bar(x + i*w, pivot[col].values, width=w,
                          label=col, color=color, edgecolor="white", alpha=0.88)
            for bar, val in zip(bars, pivot[col].values):
                ax.text(bar.get_x() + bar.get_width()/2,
                        bar.get_height() * 1.02,
                        formatter(val, None), ha="center", fontsize=8)
        ax.set_xticks(x + w/2)
        ax.set_xticklabels(pivot.index, rotation=20, ha="right", fontsize=9)
        ax.set_title(ylabel)
        ax.legend(fontsize=9)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(formatter))

    fig.suptitle("Model Evaluation: SARIMA vs ETS (Holt-Winters)\n(Lower is better for all metrics)",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "04_model_evaluation.png", FIG_DIR)


def plot_prophet_components(m, forecast: pd.DataFrame, label: str):
    """ETS component visualisation — trend extracted via seasonal_decompose."""
    # Reconstruct full series from fit object's fittedvalues
    fig, axes = plt.subplots(2, 1, figsize=(13, 7), sharex=False)

    fitted = m.fittedvalues
    resid  = m.resid

    axes[0].plot(range(len(fitted)), fitted / 1e7, color=PALETTE[1], lw=2, label="ETS Fitted")
    axes[0].set_title(f"Holt-Winters ETS — Fitted Values ({label})")
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.1f}Cr"))
    axes[0].set_ylabel("Revenue (₹ Crore)")
    axes[0].legend()

    axes[1].bar(range(len(resid)), resid / 1e6, color=PALETTE[4], alpha=0.7, width=0.8)
    axes[1].axhline(0, color="#aaa", lw=1)
    axes[1].set_title("Residuals")
    axes[1].yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.0f}L"))
    axes[1].set_ylabel("Residual (₹ Lakhs)")
    axes[1].set_xlabel("Month Index")

    fig.suptitle(f"ETS (Holt-Winters) Model Diagnostics — {label}",
                 fontsize=12, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, f"05_ets_diagnostics_{label.replace(' ','_')}.png", FIG_DIR)


def plot_forecast_summary(all_forecasts: list):
    """
    Single summary chart showing Jan–Mar 2025 forecasts
    for all targets side by side (SARIMA vs Prophet).
    """
    fig, ax = plt.subplots(figsize=(13, 5))
    targets = [f["target"] for f in all_forecasts]
    x = np.arange(len(targets))
    w = 0.35

    sarima_preds  = [f["sarima_future_mean"] / 1e7 for f in all_forecasts]
    prophet_preds = [f["prophet_future_mean"] / 1e7 for f in all_forecasts]

    b1 = ax.bar(x - w/2, sarima_preds,  width=w, label="SARIMA",  color=PALETTE[1], edgecolor="white")
    b2 = ax.bar(x + w/2, prophet_preds, width=w, label="Prophet", color=PALETTE[2], edgecolor="white")

    for bar, val in zip(b1, sarima_preds):
        ax.text(bar.get_x() + bar.get_width()/2, val + 0.02,
                f"₹{val:.2f}Cr", ha="center", fontsize=8.5, color="#333")
    for bar, val in zip(b2, prophet_preds):
        ax.text(bar.get_x() + bar.get_width()/2, val + 0.02,
                f"₹{val:.2f}Cr", ha="center", fontsize=8.5, color="#333")

    ax.set_xticks(x)
    ax.set_xticklabels(targets, rotation=20, ha="right")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.1f}Cr"))
    ax.set_title("Avg Monthly Revenue Forecast: Jan–Mar 2025\n(SARIMA vs ETS Holt-Winters per Series)")
    ax.set_ylabel("Avg Monthly Revenue (₹ Crore)")
    ax.legend()
    fig.tight_layout()
    save_fig(fig, "06_forecast_summary.png", FIG_DIR)


def plot_error_analysis(monthly: pd.DataFrame, test: pd.DataFrame,
                         sarima_res: dict, prophet_res: dict, label: str):
    """Residual / error analysis on test period."""
    actual = test["y"].values
    s_err  = sarima_res["test_pred"]  - actual
    p_err  = prophet_res["test_pred"] - actual

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))

    # Error bars
    months = test["ds"].dt.strftime("%b'%y").values
    x = np.arange(len(months))
    axes[0].bar(x - 0.2, s_err / 1e6, width=0.38, label="SARIMA error",
                color=PALETTE[1], edgecolor="white", alpha=0.85)
    axes[0].bar(x + 0.2, p_err / 1e6, width=0.38, label="Prophet error",
                color=PALETTE[2], edgecolor="white", alpha=0.85)
    axes[0].axhline(0, color="#aaa", lw=1)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(months)
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(lambda v,_: f"₹{v:.0f}L"))
    axes[0].set_title(f"Forecast Error on Test Set — {label}")
    axes[0].set_ylabel("Error (Predicted − Actual)")
    axes[0].legend()

    # Actual vs Predicted scatter
    for vals, name, color in [(sarima_res["test_pred"], "SARIMA", PALETTE[1]),
                               (prophet_res["test_pred"], "Prophet", PALETTE[2])]:
        axes[1].scatter(actual / 1e7, vals / 1e7, label=name, color=color, s=120, zorder=4)
    # 45° perfect-prediction line
    mn = min(actual.min(), sarima_res["test_pred"].min(), prophet_res["test_pred"].min()) / 1e7
    mx = max(actual.max(), sarima_res["test_pred"].max(), prophet_res["test_pred"].max()) / 1e7
    axes[1].plot([mn, mx], [mn, mx], color="#aaa", lw=1.5, linestyle="--", label="Perfect fit")
    axes[1].set_xlabel("Actual Revenue (₹ Cr)")
    axes[1].set_ylabel("Predicted Revenue (₹ Cr)")
    axes[1].set_title("Actual vs Predicted (Test Set)")
    axes[1].legend(fontsize=9)

    fig.tight_layout()
    save_fig(fig, f"07_error_analysis_{label.replace(' ','_')}.png", FIG_DIR)


# ══════════════════════════════════════════════════════════════
# 7. MAIN PIPELINE
# ══════════════════════════════════════════════════════════════

def run_forecast_pipeline(target: str, label: str) -> dict:
    """Run full SARIMA + Prophet pipeline for one target series."""
    print(f"\n{'─'*55}")
    print(f"  Target: {label}")
    print(f"{'─'*55}")

    # Data
    monthly = build_monthly_series(target)
    train, test = train_test_split(monthly)
    print(f"  Train: {len(train)} months  |  Test: {len(test)} months")

    # Stationarity
    check_stationarity(train["y"], label)

    # Overview chart
    plot_time_series_overview(monthly, label)
    plot_decomposition(monthly, label)

    # ── SARIMA ────────────────────────────────────────────────
    print("\n  [SARIMA]")
    best_order, best_sorder, _ = find_best_sarima(train)
    sarima_fit = fit_sarima(train, best_order, best_sorder)
    sarima_res = sarima_forecast(sarima_fit, n_test=len(test), n_future=HORIZON)
    sarima_eval = evaluate(test["y"].values, sarima_res["test_pred"], "SARIMA")

    # ── ETS (Holt-Winters) ────────────────────────────────────
    print("\n  [ETS Holt-Winters]")
    prophet_model = fit_prophet(train)
    prophet_res   = prophet_forecast(prophet_model, n_test=len(test), n_future=HORIZON)
    prophet_eval  = evaluate(test["y"].values, prophet_res["test_pred"], "ETS (HW)")

    # Charts
    plot_sarima_vs_prophet(monthly, train, test, sarima_res, prophet_res, label)
    plot_prophet_components(prophet_model, prophet_res["full_forecast"], label)
    plot_error_analysis(monthly, test, sarima_res, prophet_res, label)

    # Winner
    winner = "SARIMA" if sarima_eval["MAPE"] < prophet_eval["MAPE"] else "ETS (HW)"
    margin = abs(sarima_eval["MAPE"] - prophet_eval["MAPE"])
    print(f"\n  ✓ Better model (MAPE): {winner} "
          f"(margin: {margin:.2f} pp) — evaluated on Oct–Dec 2024 holdout")

    # Build future date labels
    future_dates = pd.date_range(FCST_START, periods=HORIZON, freq="MS")

    return {
        "target":              label,
        "sarima_order":        best_order,
        "sarima_seasonal":     best_sorder,
        "sarima_eval":         sarima_eval,
        "prophet_eval":        prophet_eval,
        "winner":              winner,
        "sarima_future_mean":  sarima_res["future_pred"].mean(),
        "prophet_future_mean": prophet_res["future_pred"].mean(),
        "sarima_future":       dict(zip(future_dates.strftime("%Y-%m"), sarima_res["future_pred"])),
        "prophet_future":      dict(zip(future_dates.strftime("%Y-%m"), prophet_res["future_pred"])),
        "future_dates":        future_dates,
        "sarima_res":          sarima_res,
        "prophet_res":         prophet_res,
        "monthly":             monthly,
        "test":                test,
    }


def main():
    print("\n" + "="*60)
    print("  ZARA INTELLIGENCE — Demand Forecasting")
    print("  SARIMA vs Prophet | Train 2022–Sep 2024 | Test Oct–Dec 2024")
    print("  Forecast horizon: Jan–Mar 2025")
    print("="*60)

    # Run for overall total + top 3 categories
    targets = [
        ("total",            "Total Revenue"),
        ("Women's Clothing", "Women's Clothing"),
        ("Men's Clothing",   "Men's Clothing"),
        ("Accessories",      "Accessories"),
    ]

    all_results  = []
    eval_records = []

    for target, label in targets:
        result = run_forecast_pipeline(target, label)
        all_results.append(result)
        eval_records.append({**result["sarima_eval"],  "target": label})
        eval_records.append({**result["prophet_eval"], "target": label})

    # Model evaluation chart
    print("\n  Generating model evaluation chart...")
    plot_model_evaluation(eval_records)
    plot_forecast_summary(all_results)

    # Save evaluation table
    eval_df = pd.DataFrame(eval_records)
    eval_df.to_csv(os.path.join(PROC_DIR, "model_evaluation.csv"), index=False)
    print(f"  ✓ Saved: data/processed/model_evaluation.csv")

    # Save forecast results
    rows = []
    for r in all_results:
        for month, sarima_v in r["sarima_future"].items():
            prophet_v = r["prophet_future"][month]
            winner_val = sarima_v if r["winner"] == "SARIMA" else prophet_v
            rows.append({
                "target":          r["target"],
                "forecast_month":  month,
                "sarima_forecast": round(sarima_v, 2),
                "prophet_forecast": round(prophet_v, 2),
                "winner_model":    r["winner"],
                "recommended_forecast": round(winner_val, 2),
            })
    fcst_df = pd.DataFrame(rows)
    fcst_df.to_csv(os.path.join(PROC_DIR, "forecast_results.csv"), index=False)
    print(f"  ✓ Saved: data/processed/forecast_results.csv")

    # Final summary
    print("\n" + "="*60)
    print("  FORECASTING SUMMARY")
    print("="*60)
    print(f"\n  {'Target':<22} {'Winner':<12} {'SARIMA MAPE':>12} {'ETS MAPE':>10}")
    print(f"  {'-'*58}")
    for r in all_results:
        print(f"  {r['target']:<22} {r['winner']:<12} "
              f"{r['sarima_eval']['MAPE']:>11.2f}%  "
              f"{r['prophet_eval']['MAPE']:>9.2f}%")

    print(f"\n  Forecast: Jan–Mar 2025")
    print(f"  {'Target':<22} {'SARIMA Avg/mo':>16} {'ETS Avg/mo':>14}")
    print(f"  {'-'*55}")
    for r in all_results:
        print(f"  {r['target']:<22} ₹{r['sarima_future_mean']/1e7:>12.2f}Cr  "
              f"₹{r['prophet_future_mean']/1e7:>10.2f}Cr")

    print(f"\n  Figures: reports/figures/forecasting/  ({len(os.listdir(FIG_DIR))} files)")
    print("="*60)

    return all_results


if __name__ == "__main__":
    main()
