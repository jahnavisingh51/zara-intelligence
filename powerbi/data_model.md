# Zara Intelligence — Power BI Data Model

## Connection Setup

**Source**: MySQL 8.0 on localhost  
**Database**: `zara_intelligence`  
**Connector**: MySQL Database (Get Data → MySQL Database)  
**Server**: `localhost`  **Database**: `zara_intelligence`

---

## Tables to Import

Import the following tables and views. Use **Import** mode (not DirectQuery) for performance.

| Table / View | Type | Rows | Import As |
|---|---|---|---|
| `dim_date` | Dimension | 1,096 | Table |
| `dim_customers` | Dimension | 5,000 | Table |
| `dim_products` | Dimension | 500 | Table |
| `dim_categories` | Dimension | 21 | Table |
| `dim_stores` | Dimension | 25 | Table |
| `dim_discounts` | Dimension | 36 | Table |
| `fact_orders` | Fact | 43,821 | Table |
| `fact_order_items` | Fact | 105,001 | Table |
| `fact_returns` | Fact | 6,215 | Table |
| `vw_monthly_revenue` | View | 36 | Table |
| `vw_product_performance` | View | 500 | Table |
| `vw_customer_summary` | View | 4,249 | Table |
| `vw_store_performance` | View | 25 | Table |

Additionally import these CSVs from `data/processed/`:

| File | Import As |
|---|---|
| `segmentation_final.csv` | `rfm_segments` |
| `forecast_results.csv` | `forecast_results` |
| `model_evaluation.csv` | `model_evaluation` |
| `product_performance.csv` | `product_kpis` |

---

## Relationships

Configure the following relationships in Model View.  
All are **Many-to-One** from fact to dimension. Set cross-filter to **Single** unless noted.

```
fact_orders          [order_date]    →  dim_date        [date_id]        (active)
fact_orders          [customer_id]   →  dim_customers   [customer_id]    (active)
fact_orders          [store_id]      →  dim_stores      [store_id]       (active)
fact_order_items     [order_id]      →  fact_orders     [order_id]       (active)
fact_order_items     [product_id]    →  dim_products    [product_id]     (active)
fact_order_items     [discount_id]   →  dim_discounts   [discount_id]    (active, nullable)
fact_returns         [order_id]      →  fact_orders     [order_id]       (active)
fact_returns         [product_id]    →  dim_products    [product_id]     (active)
dim_products         [subcategory_id]→  dim_categories  [subcategory_id] (active)
rfm_segments         [customer_id]   →  dim_customers   [customer_id]    (active)
```

---

## Calculated Columns (add in Power Query or DAX)

### dim_date
```
Season Label = 
SWITCH(TRUE(),
    dim_date[month_num] IN {3,4,5},   "Spring-Summer",
    dim_date[month_num] IN {6,7,8},   "Monsoon",
    dim_date[month_num] IN {9,10},    "Autumn",
    dim_date[month_num] IN {11,12,1,2},"Autumn-Winter",
    "All-Season"
)
```

### fact_order_items
```
Is Discounted = IF(fact_order_items[discount_pct] > 0, "Discounted", "Full Price")
```

### dim_customers
```
Age Band = 
SWITCH(TRUE(),
    dim_customers[age] < 25,  "18-24",
    dim_customers[age] < 35,  "25-34",
    dim_customers[age] < 45,  "35-44",
    dim_customers[age] < 55,  "45-54",
    "55+"
)
```

---

## Model Settings

- **Date table**: Mark `dim_date` as a Date Table using `date_id` column
- **Hide FK columns** in fact tables from report view (keep for relationships only)
- **Sort months**: Sort `month_name` by `month_num` in `dim_date`
- **Sort days**: Sort `day_of_week` by `day_num` in `dim_date`
- **Data category**: Set `latitude` and `longitude` in `dim_stores` to Latitude / Longitude
