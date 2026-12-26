-- =============================================================
-- Zara Intelligence — KPI Summary Dashboard
-- Business Question: What is the overall business performance?
-- =============================================================

USE zara_intelligence;

-- ─────────────────────────────────────────────
-- KPI 1: Top-Line Revenue Summary (3-Year)
-- ─────────────────────────────────────────────
SELECT
    'Overall (2022-2024)'       AS period,
    COUNT(DISTINCT fo.order_id) AS total_orders,
    COUNT(DISTINCT fo.customer_id) AS unique_customers,
    SUM(fo.final_amount_inr)    AS total_revenue_inr,
    SUM(fo.discount_amount_inr) AS total_discounts_inr,
    ROUND(SUM(fo.discount_amount_inr)/SUM(fo.subtotal_inr)*100, 2)
                                AS discount_rate_pct,
    SUM(fi.gross_profit_inr)    AS total_gross_profit_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 2)
                                AS gross_margin_pct,
    ROUND(SUM(fo.final_amount_inr)/COUNT(DISTINCT fo.order_id), 2)
                                AS avg_order_value_inr
FROM fact_orders fo
JOIN fact_order_items fi ON fo.order_id = fi.order_id
WHERE fo.order_status = 'Delivered';


-- ─────────────────────────────────────────────
-- KPI 2: Year-over-Year Performance
-- ─────────────────────────────────────────────
SELECT
    dd.year,
    COUNT(DISTINCT fo.order_id)                               AS orders,
    COUNT(DISTINCT fo.customer_id)                            AS customers,
    ROUND(SUM(fo.final_amount_inr), 0)                        AS revenue_inr,
    ROUND(SUM(fi.gross_profit_inr), 0)                        AS gross_profit_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1)
                                                              AS margin_pct,
    ROUND(SUM(fo.final_amount_inr)/COUNT(DISTINCT fo.order_id), 0)
                                                              AS aov_inr,
    -- YoY revenue growth (uses LAG via subquery)
    ROUND(
        (SUM(fo.final_amount_inr) -
         LAG(SUM(fo.final_amount_inr)) OVER (ORDER BY dd.year))
        / NULLIF(LAG(SUM(fo.final_amount_inr)) OVER (ORDER BY dd.year), 0) * 100,
    1)                                                        AS yoy_revenue_growth_pct
FROM fact_orders fo
JOIN fact_order_items fi ON fo.order_id   = fi.order_id
JOIN dim_date        dd ON fo.order_date  = dd.date_id
WHERE fo.order_status = 'Delivered'
GROUP BY dd.year
ORDER BY dd.year;


-- ─────────────────────────────────────────────
-- KPI 3: Quarterly Revenue Breakdown
-- ─────────────────────────────────────────────
SELECT
    dd.year,
    dd.quarter,
    CONCAT(dd.year, ' Q', dd.quarter)                        AS period_label,
    ROUND(SUM(fo.final_amount_inr), 0)                        AS revenue_inr,
    ROUND(SUM(fi.gross_profit_inr), 0)                        AS gross_profit_inr,
    COUNT(DISTINCT fo.order_id)                               AS orders,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct
FROM fact_orders fo
JOIN fact_order_items fi ON fo.order_id  = fi.order_id
JOIN dim_date        dd ON fo.order_date = dd.date_id
WHERE fo.order_status = 'Delivered'
GROUP BY dd.year, dd.quarter
ORDER BY dd.year, dd.quarter;


-- ─────────────────────────────────────────────
-- KPI 4: Channel Split
-- ─────────────────────────────────────────────
SELECT
    fo.channel,
    COUNT(DISTINCT fo.order_id)                               AS orders,
    ROUND(SUM(fo.final_amount_inr), 0)                        AS revenue_inr,
    ROUND(SUM(fo.final_amount_inr) /
          SUM(SUM(fo.final_amount_inr)) OVER () * 100, 1)     AS revenue_share_pct,
    ROUND(AVG(fo.final_amount_inr), 0)                        AS avg_order_value_inr,
    ROUND(SUM(fi.gross_profit_inr)/SUM(fi.line_total_inr)*100, 1) AS margin_pct
FROM fact_orders fo
JOIN fact_order_items fi ON fo.order_id = fi.order_id
WHERE fo.order_status = 'Delivered'
GROUP BY fo.channel
ORDER BY revenue_inr DESC;


-- ─────────────────────────────────────────────
-- KPI 5: Return Rate Summary
-- ─────────────────────────────────────────────
SELECT
    COUNT(DISTINCT fi.order_item_id)                          AS total_items_delivered,
    COUNT(DISTINCT fr.return_id)                              AS total_returns,
    ROUND(COUNT(DISTINCT fr.return_id) /
          COUNT(DISTINCT fi.order_item_id) * 100, 2)          AS overall_return_rate_pct,
    ROUND(SUM(fr.refund_amount_inr), 0)                       AS total_refunded_inr
FROM fact_order_items fi
JOIN fact_orders      fo ON fi.order_id      = fo.order_id
LEFT JOIN fact_returns fr ON fi.order_item_id = fr.order_item_id
WHERE fo.order_status = 'Delivered';
