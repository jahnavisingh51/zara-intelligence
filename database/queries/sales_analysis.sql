-- =============================================================
-- Zara Intelligence — Sales Performance Analysis
-- Business Questions:
--   • Which categories and products generate the most revenue?
--   • Which stores perform best?
--   • How does seasonality affect sales?
--   • What is the monthly trend?
-- =============================================================

USE zara_intelligence;

-- ─────────────────────────────────────────────
-- Q1: Revenue by Category (all years)
-- ─────────────────────────────────────────────
SELECT
    dp.category_name,
    COUNT(DISTINCT fi.order_item_id)                          AS line_items,
    SUM(fi.quantity)                                          AS units_sold,
    ROUND(SUM(fi.line_total_inr), 0)                          AS revenue_inr,
    ROUND(SUM(fi.gross_profit_inr), 0)                        AS gross_profit_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct,
    ROUND(SUM(fi.line_total_inr) /
          SUM(SUM(fi.line_total_inr)) OVER () * 100, 1)       AS revenue_share_pct,
    ROUND(AVG(fi.discount_pct), 1)                            AS avg_discount_pct
FROM fact_order_items fi
JOIN fact_orders      fo ON fi.order_id   = fo.order_id
JOIN dim_products     dp ON fi.product_id = dp.product_id
WHERE fo.order_status = 'Delivered'
GROUP BY dp.category_name
ORDER BY revenue_inr DESC;


-- ─────────────────────────────────────────────
-- Q2: Revenue by Sub-Category
-- ─────────────────────────────────────────────
SELECT
    dp.category_name,
    dp.subcategory_name,
    SUM(fi.quantity)                                          AS units_sold,
    ROUND(SUM(fi.line_total_inr), 0)                          AS revenue_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct,
    ROUND(AVG(dp.retail_price_inr), 0)                        AS avg_retail_price_inr
FROM fact_order_items fi
JOIN fact_orders      fo ON fi.order_id   = fo.order_id
JOIN dim_products     dp ON fi.product_id = dp.product_id
WHERE fo.order_status = 'Delivered'
GROUP BY dp.category_name, dp.subcategory_name
ORDER BY revenue_inr DESC;


-- ─────────────────────────────────────────────
-- Q3: Top 20 Products by Revenue
-- ─────────────────────────────────────────────
SELECT
    dp.product_id,
    dp.product_name,
    dp.category_name,
    dp.subcategory_name,
    dp.retail_price_inr,
    SUM(fi.quantity)                                          AS units_sold,
    ROUND(SUM(fi.line_total_inr), 0)                          AS revenue_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct,
    ROUND(AVG(fi.discount_pct), 1)                            AS avg_discount_pct
FROM fact_order_items fi
JOIN fact_orders      fo ON fi.order_id   = fo.order_id
JOIN dim_products     dp ON fi.product_id = dp.product_id
WHERE fo.order_status = 'Delivered'
GROUP BY dp.product_id, dp.product_name, dp.category_name,
         dp.subcategory_name, dp.retail_price_inr
ORDER BY revenue_inr DESC
LIMIT 20;


-- ─────────────────────────────────────────────
-- Q4: Store Performance Ranking
-- ─────────────────────────────────────────────
SELECT
    ds.store_id,
    ds.store_name,
    ds.city,
    ds.city_tier,
    ds.store_type,
    ds.store_size,
    COUNT(DISTINCT fo.order_id)                               AS orders,
    ROUND(SUM(fo.final_amount_inr), 0)                        AS revenue_inr,
    ROUND(SUM(fo.final_amount_inr) /
          SUM(SUM(fo.final_amount_inr)) OVER () * 100, 1)     AS revenue_share_pct,
    ROUND(AVG(fo.final_amount_inr), 0)                        AS aov_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct,
    RANK() OVER (ORDER BY SUM(fo.final_amount_inr) DESC)      AS revenue_rank
FROM fact_orders        fo
JOIN fact_order_items   fi ON fo.order_id   = fi.order_id
JOIN dim_stores         ds ON fo.store_id   = ds.store_id
WHERE fo.order_status = 'Delivered'
GROUP BY ds.store_id, ds.store_name, ds.city, ds.city_tier, ds.store_type, ds.store_size
ORDER BY revenue_inr DESC;


-- ─────────────────────────────────────────────
-- Q5: Revenue by City Tier (Tier 1 vs Tier 2)
-- ─────────────────────────────────────────────
SELECT
    ds.city_tier,
    ds.city,
    ROUND(SUM(fo.final_amount_inr), 0)                        AS revenue_inr,
    COUNT(DISTINCT fo.order_id)                               AS orders,
    COUNT(DISTINCT fo.customer_id)                            AS unique_customers,
    ROUND(AVG(fo.final_amount_inr), 0)                        AS aov_inr
FROM fact_orders fo
JOIN dim_stores  ds ON fo.store_id = ds.store_id
WHERE fo.order_status = 'Delivered'
GROUP BY ds.city_tier, ds.city
ORDER BY ds.city_tier, revenue_inr DESC;


-- ─────────────────────────────────────────────
-- Q6: Monthly Revenue Trend with Running Total
-- (Window function + CTE)
-- ─────────────────────────────────────────────
WITH monthly AS (
    SELECT
        dd.year,
        dd.month_num,
        dd.month_name,
        ROUND(SUM(fo.final_amount_inr), 0)   AS revenue_inr,
        ROUND(SUM(fi.gross_profit_inr), 0)   AS gross_profit_inr,
        COUNT(DISTINCT fo.order_id)          AS orders
    FROM fact_orders        fo
    JOIN fact_order_items   fi ON fo.order_id  = fi.order_id
    JOIN dim_date           dd ON fo.order_date = dd.date_id
    WHERE fo.order_status = 'Delivered'
    GROUP BY dd.year, dd.month_num, dd.month_name
)
SELECT
    year,
    month_num,
    month_name,
    revenue_inr,
    gross_profit_inr,
    orders,
    ROUND(gross_profit_inr / NULLIF(revenue_inr, 0) * 100, 1) AS margin_pct,
    SUM(revenue_inr) OVER (PARTITION BY year ORDER BY month_num)
                                                               AS ytd_revenue_inr,
    ROUND(
        (revenue_inr - LAG(revenue_inr) OVER (PARTITION BY month_num ORDER BY year))
        / NULLIF(LAG(revenue_inr) OVER (PARTITION BY month_num ORDER BY year), 0) * 100,
    1)                                                         AS mom_yoy_growth_pct
FROM monthly
ORDER BY year, month_num;


-- ─────────────────────────────────────────────
-- Q7: Festive vs Non-Festive Period Revenue
-- ─────────────────────────────────────────────
SELECT
    dd.is_festive_period,
    CASE dd.is_festive_period WHEN 1 THEN 'Festive Period' ELSE 'Regular Period' END AS period_type,
    COUNT(DISTINCT fo.order_id)                               AS orders,
    ROUND(SUM(fo.final_amount_inr), 0)                        AS revenue_inr,
    ROUND(AVG(fo.final_amount_inr), 0)                        AS avg_order_value_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct
FROM fact_orders        fo
JOIN fact_order_items   fi ON fo.order_id  = fi.order_id
JOIN dim_date           dd ON fo.order_date = dd.date_id
WHERE fo.order_status = 'Delivered'
GROUP BY dd.is_festive_period
ORDER BY dd.is_festive_period DESC;


-- ─────────────────────────────────────────────
-- Q8: Weekend vs Weekday Sales Pattern
-- ─────────────────────────────────────────────
SELECT
    dd.day_of_week,
    dd.is_weekend,
    COUNT(DISTINCT fo.order_id)                               AS total_orders,
    ROUND(SUM(fo.final_amount_inr), 0)                        AS total_revenue_inr,
    ROUND(AVG(fo.final_amount_inr), 0)                        AS avg_order_value_inr,
    ROUND(COUNT(DISTINCT fo.order_id) * 1.0 /
          (SELECT COUNT(DISTINCT date_id) FROM dim_date
           WHERE day_of_week = dd.day_of_week), 1)            AS avg_daily_orders
FROM fact_orders fo
JOIN dim_date    dd ON fo.order_date = dd.date_id
WHERE fo.order_status = 'Delivered'
GROUP BY dd.day_of_week, dd.is_weekend
ORDER BY FIELD(dd.day_of_week,'Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday');
