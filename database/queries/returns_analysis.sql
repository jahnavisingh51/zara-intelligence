-- =============================================================
-- Zara Intelligence — Returns Analysis
-- Business Questions:
--   • Which products / categories have highest return rates?
--   • What are the most common return reasons?
--   • How do returns vary by channel and segment?
-- =============================================================

USE zara_intelligence;

-- ─────────────────────────────────────────────
-- Q1: Return Rate by Category
-- ─────────────────────────────────────────────
SELECT
    dp.category_name,
    COUNT(DISTINCT fi.order_item_id)                          AS items_delivered,
    COUNT(DISTINCT fr.return_id)                              AS items_returned,
    ROUND(COUNT(DISTINCT fr.return_id) /
          COUNT(DISTINCT fi.order_item_id) * 100, 2)          AS return_rate_pct,
    ROUND(SUM(fr.refund_amount_inr), 0)                       AS total_refunded_inr
FROM fact_order_items   fi
JOIN fact_orders        fo  ON fi.order_id      = fo.order_id
JOIN dim_products       dp  ON fi.product_id    = dp.product_id
LEFT JOIN fact_returns  fr  ON fi.order_item_id = fr.order_item_id
WHERE fo.order_status = 'Delivered'
GROUP BY dp.category_name
ORDER BY return_rate_pct DESC;


-- ─────────────────────────────────────────────
-- Q2: Top 20 Highest Return-Rate Products
-- ─────────────────────────────────────────────
SELECT
    dp.product_id,
    dp.product_name,
    dp.category_name,
    dp.is_high_return,
    COUNT(DISTINCT fi.order_item_id)                          AS items_delivered,
    COUNT(DISTINCT fr.return_id)                              AS items_returned,
    ROUND(COUNT(DISTINCT fr.return_id) /
          COUNT(DISTINCT fi.order_item_id) * 100, 1)          AS return_rate_pct,
    ROUND(SUM(fr.refund_amount_inr), 0)                       AS refunded_inr
FROM fact_order_items   fi
JOIN fact_orders        fo  ON fi.order_id      = fo.order_id
JOIN dim_products       dp  ON fi.product_id    = dp.product_id
LEFT JOIN fact_returns  fr  ON fi.order_item_id = fr.order_item_id
WHERE fo.order_status = 'Delivered'
GROUP BY dp.product_id, dp.product_name, dp.category_name, dp.is_high_return
HAVING items_delivered >= 30     -- minimum volume for meaningful rate
ORDER BY return_rate_pct DESC
LIMIT 20;


-- ─────────────────────────────────────────────
-- Q3: Return Reasons Distribution
-- ─────────────────────────────────────────────
SELECT
    return_reason,
    COUNT(return_id)                                          AS returns,
    ROUND(COUNT(return_id) / SUM(COUNT(return_id)) OVER () * 100, 1)
                                                              AS pct_of_total,
    ROUND(SUM(refund_amount_inr), 0)                          AS refunded_inr
FROM fact_returns
GROUP BY return_reason
ORDER BY returns DESC;


-- ─────────────────────────────────────────────
-- Q4: Return Rate by Channel
-- ─────────────────────────────────────────────
SELECT
    fo.channel,
    COUNT(DISTINCT fi.order_item_id)                          AS items_delivered,
    COUNT(DISTINCT fr.return_id)                              AS items_returned,
    ROUND(COUNT(DISTINCT fr.return_id) /
          COUNT(DISTINCT fi.order_item_id) * 100, 2)          AS return_rate_pct
FROM fact_order_items   fi
JOIN fact_orders        fo  ON fi.order_id      = fo.order_id
LEFT JOIN fact_returns  fr  ON fi.order_item_id = fr.order_item_id
WHERE fo.order_status = 'Delivered'
GROUP BY fo.channel
ORDER BY return_rate_pct DESC;


-- ─────────────────────────────────────────────
-- Q5: Return Resolution Mix
-- ─────────────────────────────────────────────
SELECT
    return_resolution,
    COUNT(return_id)                                          AS returns,
    ROUND(COUNT(return_id) / SUM(COUNT(return_id)) OVER () * 100, 1)
                                                              AS pct_of_total,
    ROUND(SUM(refund_amount_inr), 0)                          AS total_value_inr
FROM fact_returns
GROUP BY return_resolution
ORDER BY returns DESC;


-- ─────────────────────────────────────────────
-- Q6: Return Rate by Customer Segment
-- ─────────────────────────────────────────────
SELECT
    dc.customer_segment,
    COUNT(DISTINCT fi.order_item_id)                          AS items_delivered,
    COUNT(DISTINCT fr.return_id)                              AS items_returned,
    ROUND(COUNT(DISTINCT fr.return_id) /
          COUNT(DISTINCT fi.order_item_id) * 100, 2)          AS return_rate_pct,
    ROUND(SUM(fr.refund_amount_inr), 0)                       AS refunded_inr
FROM fact_order_items   fi
JOIN fact_orders        fo  ON fi.order_id      = fo.order_id
JOIN dim_customers      dc  ON fo.customer_id   = dc.customer_id
LEFT JOIN fact_returns  fr  ON fi.order_item_id = fr.order_item_id
WHERE fo.order_status = 'Delivered'
GROUP BY dc.customer_segment
ORDER BY return_rate_pct DESC;


-- ─────────────────────────────────────────────
-- Q7: Monthly Return Trend
-- ─────────────────────────────────────────────
SELECT
    YEAR(fr.return_date)   AS year,
    MONTH(fr.return_date)  AS month_num,
    DATE_FORMAT(fr.return_date, '%b')  AS month_name,
    COUNT(fr.return_id)                                       AS returns,
    ROUND(SUM(fr.refund_amount_inr), 0)                       AS refunded_inr
FROM fact_returns fr
GROUP BY YEAR(fr.return_date), MONTH(fr.return_date), DATE_FORMAT(fr.return_date, '%b')
ORDER BY year, month_num;
