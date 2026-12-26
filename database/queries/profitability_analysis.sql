-- =============================================================
-- Zara Intelligence — Profitability & Discount Analysis
-- Business Questions:
--   • Which products have highest / lowest margins?
--   • How do discounts erode gross profit?
--   • What is the net profitability after returns?
--   • Which discount campaigns are most/least profitable?
-- =============================================================

USE zara_intelligence;

-- ─────────────────────────────────────────────
-- Q1: Gross Margin by Category (discounted vs full price)
-- ─────────────────────────────────────────────
SELECT
    dp.category_name,
    CASE WHEN fi.discount_pct > 0 THEN 'Discounted' ELSE 'Full Price' END AS price_type,
    COUNT(fi.order_item_id)                                   AS line_items,
    ROUND(SUM(fi.line_total_inr), 0)                          AS revenue_inr,
    ROUND(SUM(fi.gross_profit_inr), 0)                        AS gross_profit_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS gross_margin_pct,
    ROUND(AVG(fi.discount_pct), 1)                            AS avg_discount_pct
FROM fact_order_items   fi
JOIN fact_orders        fo ON fi.order_id   = fo.order_id
JOIN dim_products       dp ON fi.product_id = dp.product_id
WHERE fo.order_status = 'Delivered'
GROUP BY dp.category_name,
         CASE WHEN fi.discount_pct > 0 THEN 'Discounted' ELSE 'Full Price' END
ORDER BY dp.category_name, price_type;


-- ─────────────────────────────────────────────
-- Q2: Top 15 Highest-Margin Products
-- ─────────────────────────────────────────────
SELECT
    dp.product_id,
    dp.product_name,
    dp.category_name,
    dp.retail_price_inr,
    dp.gross_margin_pct                                       AS catalogue_margin_pct,
    SUM(fi.quantity)                                          AS units_sold,
    ROUND(SUM(fi.line_total_inr), 0)                          AS revenue_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS realized_margin_pct,
    ROUND(AVG(fi.discount_pct), 1)                            AS avg_discount_pct
FROM fact_order_items   fi
JOIN fact_orders        fo ON fi.order_id   = fo.order_id
JOIN dim_products       dp ON fi.product_id = dp.product_id
WHERE fo.order_status = 'Delivered'
GROUP BY dp.product_id, dp.product_name, dp.category_name,
         dp.retail_price_inr, dp.gross_margin_pct
HAVING SUM(fi.quantity) > 20   -- filter out near-zero sellers for meaningful margin
ORDER BY realized_margin_pct DESC
LIMIT 15;


-- ─────────────────────────────────────────────
-- Q3: Discount Campaign Profitability Analysis
-- ─────────────────────────────────────────────
SELECT
    dd.discount_id,
    dd.campaign_name,
    dd.discount_type,
    dd.discount_pct,
    dd.start_date,
    dd.end_date,
    DATEDIFF(dd.end_date, dd.start_date) + 1                  AS campaign_days,
    COUNT(fi.order_item_id)                                   AS items_sold,
    ROUND(SUM(fi.unit_price_inr * fi.quantity), 0)            AS revenue_at_full_price_inr,
    ROUND(SUM(fi.line_total_inr), 0)                          AS actual_revenue_inr,
    ROUND(SUM(fi.unit_price_inr * fi.quantity) -
          SUM(fi.line_total_inr), 0)                          AS discount_given_inr,
    ROUND(SUM(fi.gross_profit_inr), 0)                        AS gross_profit_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct
FROM dim_discounts      dd
JOIN fact_order_items   fi ON dd.discount_id = fi.discount_id
JOIN fact_orders        fo ON fi.order_id    = fo.order_id
WHERE fo.order_status = 'Delivered'
GROUP BY dd.discount_id, dd.campaign_name, dd.discount_type,
         dd.discount_pct, dd.start_date, dd.end_date
ORDER BY actual_revenue_inr DESC;


-- ─────────────────────────────────────────────
-- Q4: Discount Elasticity — Revenue Uplift vs Margin Cost
-- (Compares each discount period to same period prior year)
-- ─────────────────────────────────────────────
WITH disc_periods AS (
    SELECT
        dd.campaign_name,
        dd.discount_type,
        dd.discount_pct,
        dd.start_date,
        dd.end_date,
        YEAR(dd.start_date)                                   AS disc_year
    FROM dim_discounts dd
    WHERE dd.discount_type IN ('End-of-Season','Festive','Flash Sale')
),
period_revenue AS (
    SELECT
        dp_ref.campaign_name,
        dp_ref.discount_pct,
        dp_ref.disc_year,
        COUNT(DISTINCT fo.order_id)                           AS orders,
        ROUND(SUM(fo.final_amount_inr), 0)                    AS revenue_inr,
        ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct
    FROM disc_periods dp_ref
    JOIN fact_orders  fo ON fo.order_date BETWEEN dp_ref.start_date AND dp_ref.end_date
    JOIN fact_order_items fi ON fo.order_id = fi.order_id
    WHERE fo.order_status = 'Delivered'
    GROUP BY dp_ref.campaign_name, dp_ref.discount_pct, dp_ref.disc_year
)
SELECT *,
    SUM(revenue_inr) OVER (PARTITION BY disc_year) AS total_disc_revenue_that_year
FROM period_revenue
ORDER BY disc_year, revenue_inr DESC;


-- ─────────────────────────────────────────────
-- Q5: Net Profitability after Returns
-- (Gross profit minus refunds)
-- ─────────────────────────────────────────────
WITH delivered_profit AS (
    SELECT
        dp.category_name,
        SUM(fi.gross_profit_inr)        AS gross_profit_inr,
        SUM(fi.line_total_inr)          AS revenue_inr
    FROM fact_order_items   fi
    JOIN fact_orders        fo ON fi.order_id   = fo.order_id
    JOIN dim_products       dp ON fi.product_id = dp.product_id
    WHERE fo.order_status = 'Delivered'
    GROUP BY dp.category_name
),
return_costs AS (
    SELECT
        dp.category_name,
        SUM(fr.refund_amount_inr)       AS total_refunded_inr,
        COUNT(fr.return_id)             AS returns
    FROM fact_returns    fr
    JOIN dim_products    dp ON fr.product_id = dp.product_id
    GROUP BY dp.category_name
)
SELECT
    d.category_name,
    ROUND(d.revenue_inr, 0)                                   AS gross_revenue_inr,
    ROUND(d.gross_profit_inr, 0)                              AS gross_profit_inr,
    ROUND(COALESCE(r.total_refunded_inr, 0), 0)               AS refunds_inr,
    ROUND(d.gross_profit_inr - COALESCE(r.total_refunded_inr, 0), 0) AS net_profit_inr,
    ROUND((d.gross_profit_inr - COALESCE(r.total_refunded_inr, 0))
          / NULLIF(d.revenue_inr, 0) * 100, 1)                AS net_margin_pct,
    COALESCE(r.returns, 0)                                    AS total_returns
FROM delivered_profit d
LEFT JOIN return_costs r ON d.category_name = r.category_name
ORDER BY net_profit_inr DESC;
