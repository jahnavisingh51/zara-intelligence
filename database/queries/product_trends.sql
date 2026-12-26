-- =============================================================
-- Zara Intelligence — Fashion & Product Trend Queries
-- Business Questions:
--   • How does seasonal demand shift across product seasons?
--   • Which colours and sizes sell most?
--   • How has each category grown year-over-year?
-- =============================================================

USE zara_intelligence;

-- ─────────────────────────────────────────────
-- Q1: Category Revenue by Month (Seasonality Grid)
-- ─────────────────────────────────────────────
SELECT
    dp.category_name,
    dd.month_num,
    dd.month_name,
    ROUND(SUM(fi.line_total_inr), 0)   AS revenue_inr,
    SUM(fi.quantity)                   AS units_sold
FROM fact_order_items fi
JOIN fact_orders      fo ON fi.order_id   = fo.order_id
JOIN dim_date         dd ON fo.order_date = dd.date_id
JOIN dim_products     dp ON fi.product_id = dp.product_id
WHERE fo.order_status = 'Delivered'
GROUP BY dp.category_name, dd.month_num, dd.month_name
ORDER BY dp.category_name, dd.month_num;


-- ─────────────────────────────────────────────
-- Q2: Product Season vs Calendar Month Demand
-- (Proves summer clothing peaks in summer months, etc.)
-- ─────────────────────────────────────────────
SELECT
    dp.season              AS product_season,
    dd.month_num,
    dd.month_name,
    ROUND(SUM(fi.line_total_inr), 0)   AS revenue_inr,
    SUM(fi.quantity)                   AS units_sold,
    ROUND(AVG(fi.discount_pct), 1)     AS avg_discount_pct
FROM fact_order_items fi
JOIN fact_orders      fo ON fi.order_id   = fo.order_id
JOIN dim_date         dd ON fo.order_date = dd.date_id
JOIN dim_products     dp ON fi.product_id = dp.product_id
WHERE fo.order_status = 'Delivered'
GROUP BY dp.season, dd.month_num, dd.month_name
ORDER BY dp.season, dd.month_num;


-- ─────────────────────────────────────────────
-- Q3: Top Colours by Revenue
-- ─────────────────────────────────────────────
SELECT
    fi.colour,
    COUNT(fi.order_item_id)            AS times_purchased,
    SUM(fi.quantity)                   AS units_sold,
    ROUND(SUM(fi.line_total_inr), 0)   AS revenue_inr,
    ROUND(SUM(fi.line_total_inr) /
          SUM(SUM(fi.line_total_inr)) OVER () * 100, 1) AS revenue_share_pct
FROM fact_order_items fi
JOIN fact_orders      fo ON fi.order_id = fo.order_id
WHERE fo.order_status = 'Delivered'
  AND fi.colour IS NOT NULL
GROUP BY fi.colour
ORDER BY revenue_inr DESC
LIMIT 20;


-- ─────────────────────────────────────────────
-- Q4: Size Distribution by Category
-- ─────────────────────────────────────────────
SELECT
    dp.category_name,
    fi.size,
    SUM(fi.quantity)                   AS units_sold,
    ROUND(SUM(fi.quantity) /
          SUM(SUM(fi.quantity)) OVER (PARTITION BY dp.category_name) * 100, 1)
                                       AS size_share_pct
FROM fact_order_items fi
JOIN fact_orders      fo ON fi.order_id   = fo.order_id
JOIN dim_products     dp ON fi.product_id = dp.product_id
WHERE fo.order_status = 'Delivered'
  AND fi.size IS NOT NULL
  AND dp.category_name IN ('Women''s Clothing', 'Men''s Clothing')
GROUP BY dp.category_name, fi.size
ORDER BY dp.category_name,
         FIELD(fi.size, 'XS','S','M','L','XL','XXL');


-- ─────────────────────────────────────────────
-- Q5: Year-over-Year Category Growth
-- ─────────────────────────────────────────────
WITH yearly AS (
    SELECT
        dp.category_name,
        dd.year,
        ROUND(SUM(fi.line_total_inr), 0) AS revenue_inr
    FROM fact_order_items fi
    JOIN fact_orders      fo ON fi.order_id   = fo.order_id
    JOIN dim_date         dd ON fo.order_date = dd.date_id
    JOIN dim_products     dp ON fi.product_id = dp.product_id
    WHERE fo.order_status = 'Delivered'
    GROUP BY dp.category_name, dd.year
)
SELECT
    category_name,
    year,
    revenue_inr,
    LAG(revenue_inr) OVER (PARTITION BY category_name ORDER BY year)
                                       AS prior_year_inr,
    ROUND(
        (revenue_inr - LAG(revenue_inr) OVER (PARTITION BY category_name ORDER BY year))
        / NULLIF(LAG(revenue_inr) OVER (PARTITION BY category_name ORDER BY year), 0) * 100,
    1)                                 AS yoy_growth_pct
FROM yearly
ORDER BY category_name, year;


-- ─────────────────────────────────────────────
-- Q6: Indian Event Impact on Sales
-- ─────────────────────────────────────────────
SELECT
    dd.indian_event,
    COUNT(DISTINCT fo.order_id)          AS orders,
    ROUND(SUM(fo.final_amount_inr), 0)   AS revenue_inr,
    ROUND(AVG(fo.final_amount_inr), 0)   AS avg_order_value_inr,
    ROUND(AVG(fi.discount_pct), 1)       AS avg_discount_pct,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct
FROM fact_orders        fo
JOIN fact_order_items   fi ON fo.order_id  = fi.order_id
JOIN dim_date           dd ON fo.order_date = dd.date_id
WHERE fo.order_status = 'Delivered'
  AND dd.indian_event IS NOT NULL
GROUP BY dd.indian_event
ORDER BY revenue_inr DESC;
