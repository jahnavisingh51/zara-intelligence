# Zara Intelligence — DAX Measures Reference

Create a dedicated **Measures Table** (blank table named `_Measures`) and place all measures there.

---

## Table of Contents
1. [Core Revenue Measures](#1-core-revenue-measures)
2. [Order Metrics](#2-order-metrics)
3. [Profitability Measures](#3-profitability-measures)
4. [Customer Measures](#4-customer-measures)
5. [Return Measures](#5-return-measures)
6. [Inventory Measures](#6-inventory-measures)
7. [Time Intelligence](#7-time-intelligence)
8. [Forecasting Measures](#8-forecasting-measures)
9. [KPI Card Measures](#9-kpi-card-measures)

---

## 1. Core Revenue Measures

```dax
Total Revenue =
CALCULATE(
    SUMX(fact_order_items, fact_order_items[line_total_inr]),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Total Revenue (All Channels) =
CALCULATE([Total Revenue], REMOVEFILTERS(fact_orders[channel]))
```

```dax
Subtotal Revenue =
CALCULATE(
    SUM(fact_orders[subtotal_inr]),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Total Discount Given =
CALCULATE(
    SUM(fact_orders[discount_amount_inr]),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Discount Rate % =
DIVIDE([Total Discount Given], [Subtotal Revenue], 0) * 100
```

```dax
Revenue per Customer =
DIVIDE([Total Revenue], [Unique Customers], 0)
```

---

## 2. Order Metrics

```dax
Total Orders =
CALCULATE(
    DISTINCTCOUNT(fact_orders[order_id]),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Total Items Sold =
CALCULATE(
    SUM(fact_order_items[quantity]),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Avg Order Value =
DIVIDE([Total Revenue], [Total Orders], 0)
```

```dax
Unique Customers =
CALCULATE(
    DISTINCTCOUNT(fact_orders[customer_id]),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Orders per Customer =
DIVIDE([Total Orders], [Unique Customers], 0)
```

```dax
Cancellation Rate % =
VAR TotalAll = CALCULATE(DISTINCTCOUNT(fact_orders[order_id]), REMOVEFILTERS(fact_orders[order_status]))
VAR Cancelled = CALCULATE(DISTINCTCOUNT(fact_orders[order_id]), fact_orders[order_status] = "Cancelled")
RETURN DIVIDE(Cancelled, TotalAll, 0) * 100
```

---

## 3. Profitability Measures

```dax
Total COGS =
CALCULATE(
    SUMX(fact_order_items, fact_order_items[cost_price_inr] * fact_order_items[quantity]),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Total Gross Profit =
CALCULATE(
    SUM(fact_order_items[gross_profit_inr]),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Gross Margin % =
DIVIDE([Total Gross Profit], [Total Revenue], 0) * 100
```

```dax
Net Profit (After Returns) =
[Total Gross Profit] - [Total Refunds]
```

```dax
Net Margin % =
DIVIDE([Net Profit (After Returns)], [Total Revenue], 0) * 100
```

```dax
Avg Unit Price =
CALCULATE(
    AVERAGE(fact_order_items[unit_price_inr]),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Avg Discount % =
CALCULATE(
    AVERAGEX(
        FILTER(fact_order_items, fact_order_items[discount_pct] > 0),
        fact_order_items[discount_pct]
    ),
    fact_orders[order_status] = "Delivered"
)
```

```dax
Margin at Full Price =
CALCULATE(
    DIVIDE(
        SUM(fact_order_items[gross_profit_inr]),
        SUM(fact_order_items[line_total_inr]),
        0
    ) * 100,
    fact_order_items[discount_pct] = 0,
    fact_orders[order_status] = "Delivered"
)
```

```dax
Margin at Discount =
CALCULATE(
    DIVIDE(
        SUM(fact_order_items[gross_profit_inr]),
        SUM(fact_order_items[line_total_inr]),
        0
    ) * 100,
    fact_order_items[discount_pct] > 0,
    fact_orders[order_status] = "Delivered"
)
```

```dax
Margin Erosion from Discounts =
[Margin at Full Price] - [Margin at Discount]
```

---

## 4. Customer Measures

```dax
Champion Revenue =
CALCULATE(
    [Total Revenue],
    dim_customers[customer_segment] = "Champions"
)
```

```dax
Champion Revenue Share % =
DIVIDE([Champion Revenue], [Total Revenue], 0) * 100
```

```dax
Repeat Purchase Rate % =
VAR CustomersWithOrders =
    CALCULATETABLE(
        SUMMARIZE(fact_orders, fact_orders[customer_id], "OrderCount",
                  DISTINCTCOUNT(fact_orders[order_id])),
        fact_orders[order_status] = "Delivered"
    )
VAR RepeatCustomers =
    COUNTROWS(FILTER(CustomersWithOrders, [OrderCount] >= 2))
VAR TotalBuyers =
    COUNTROWS(CustomersWithOrders)
RETURN DIVIDE(RepeatCustomers, TotalBuyers, 0) * 100
```

```dax
Avg Customer Lifetime Value =
DIVIDE(
    CALCULATE(SUM(fact_orders[final_amount_inr]),
              fact_orders[order_status] = "Delivered"),
    DISTINCTCOUNT(fact_orders[customer_id]),
    0
)
```

```dax
New Customers =
CALCULATE(
    DISTINCTCOUNT(fact_orders[customer_id]),
    fact_orders[order_status] = "Delivered",
    dim_customers[customer_segment] = "New"
)
```

```dax
At Risk Customers =
CALCULATE(
    DISTINCTCOUNT(dim_customers[customer_id]),
    dim_customers[customer_segment] = "At Risk"
)
```

```dax
Customer Segment Revenue % =
DIVIDE([Total Revenue],
       CALCULATE([Total Revenue], REMOVEFILTERS(dim_customers[customer_segment])),
       0) * 100
```

---

## 5. Return Measures

```dax
Total Returns =
COUNTROWS(fact_returns)
```

```dax
Total Refunds =
SUM(fact_returns[refund_amount_inr])
```

```dax
Return Rate % =
VAR DeliveredItems =
    CALCULATE(
        COUNTROWS(fact_order_items),
        fact_orders[order_status] = "Delivered"
    )
RETURN DIVIDE([Total Returns], DeliveredItems, 0) * 100
```

```dax
Online Return Rate % =
CALCULATE([Return Rate %], fact_orders[channel] = "Online")
```

```dax
In-Store Return Rate % =
CALCULATE([Return Rate %], fact_orders[channel] = "In-store")
```

```dax
High Return Product Rate % =
CALCULATE(
    [Return Rate %],
    dim_products[is_high_return] = 1
)
```

---

## 6. Inventory Measures

```dax
Current Stockout Count =
CALCULATE(
    COUNTROWS(
        FILTER(
            fact_inventory,
            fact_inventory[is_stockout] = 1 &&
            fact_inventory[snapshot_date] = MAX(fact_inventory[snapshot_date])
        )
    )
)
```

```dax
Avg Weeks of Supply =
CALCULATE(
    AVERAGE(fact_inventory[weeks_of_supply]),
    fact_inventory[snapshot_date] = MAX(fact_inventory[snapshot_date])
)
```

```dax
Stockout Rate % =
DIVIDE(
    CALCULATE(SUM(fact_inventory[is_stockout])),
    COUNTROWS(fact_inventory),
    0
) * 100
```

```dax
Total Units Restocked =
SUM(fact_inventory[units_restocked])
```

---

## 7. Time Intelligence

```dax
Revenue LY =
CALCULATE([Total Revenue], SAMEPERIODLASTYEAR(dim_date[date_id]))
```

```dax
Revenue YoY Growth % =
VAR CurrentRev = [Total Revenue]
VAR LastYearRev = [Revenue LY]
RETURN
    IF(
        ISBLANK(LastYearRev) || LastYearRev = 0,
        BLANK(),
        DIVIDE(CurrentRev - LastYearRev, LastYearRev, 0) * 100
    )
```

```dax
Revenue MTD =
CALCULATE([Total Revenue], DATESMTD(dim_date[date_id]))
```

```dax
Revenue YTD =
CALCULATE([Total Revenue], DATESYTD(dim_date[date_id]))
```

```dax
Revenue YTD LY =
CALCULATE([Total Revenue], DATESYTD(SAMEPERIODLASTYEAR(dim_date[date_id])))
```

```dax
YTD Growth % =
DIVIDE([Revenue YTD] - [Revenue YTD LY], [Revenue YTD LY], 0) * 100
```

```dax
3-Month Rolling Revenue =
CALCULATE(
    [Total Revenue],
    DATESINPERIOD(dim_date[date_id], LASTDATE(dim_date[date_id]), -3, MONTH)
)
```

```dax
Revenue MoM Change % =
VAR CurrentMonth = [Total Revenue]
VAR PrevMonth = CALCULATE([Total Revenue], PREVIOUSMONTH(dim_date[date_id]))
RETURN DIVIDE(CurrentMonth - PrevMonth, PrevMonth, 0) * 100
```

---

## 8. Forecasting Measures

```dax
SARIMA Forecast =
CALCULATE(
    SUM(forecast_results[sarima_forecast]),
    forecast_results[target] = "Total Revenue"
)
```

```dax
ETS Forecast =
CALCULATE(
    SUM(forecast_results[recommended_forecast]),
    forecast_results[target] = "Total Revenue"
)
```

```dax
Recommended Forecast =
SUM(forecast_results[recommended_forecast])
```

```dax
Forecast vs Actual Variance =
[Total Revenue] - [Recommended Forecast]
```

---

## 9. KPI Card Measures

These are formatted display measures for the KPI card visuals on the Executive page.

```dax
KPI Revenue Display =
"₹" & FORMAT([Total Revenue] / 10000000, "#,##0.00") & " Cr"
```

```dax
KPI Margin Display =
FORMAT([Gross Margin %], "0.0") & "%"
```

```dax
KPI AOV Display =
"₹" & FORMAT([Avg Order Value], "#,##0")
```

```dax
KPI Return Rate Display =
FORMAT([Return Rate %], "0.00") & "%"
```

```dax
KPI YoY Arrow =
VAR Growth = [Revenue YoY Growth %]
RETURN
    IF(ISBLANK(Growth), "—",
       IF(Growth >= 0,
          "▲ " & FORMAT(Growth, "0.0") & "%",
          "▼ " & FORMAT(ABS(Growth), "0.0") & "%"
       )
    )
```

```dax
KPI Repeat Rate Display =
FORMAT([Repeat Purchase Rate %], "0.0") & "%"
```

```dax
KPI Champion Share Display =
FORMAT([Champion Revenue Share %], "0.0") & "%"
```
