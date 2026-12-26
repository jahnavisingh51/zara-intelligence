-- =============================================================
-- Zara Intelligence — Customer Intelligence Queries
-- Business Questions:
--   • Which segments contribute most revenue?
--   • What is the repeat purchase rate?
--   • What is average customer lifetime value by segment?
--   • How do new vs returning customers compare?
-- =============================================================

USE zara_intelligence;

-- ─────────────────────────────────────────────
-- Q1: Revenue Contribution by Customer Segment
-- ─────────────────────────────────────────────
SELECT
    dc.customer_segment,
    COUNT(DISTINCT dc.customer_id)                            AS customers,
    COUNT(DISTINCT fo.order_id)                               AS total_orders,
    ROUND(SUM(fo.final_amount_inr), 0)                        AS total_revenue_inr,
    ROUND(AVG(fo.final_amount_inr), 0)                        AS avg_order_value_inr,
    ROUND(SUM(fo.final_amount_inr) /
          SUM(SUM(fo.final_amount_inr)) OVER () * 100, 1)     AS revenue_share_pct,
    ROUND(SUM(fo.final_amount_inr) /
          COUNT(DISTINCT dc.customer_id), 0)                  AS revenue_per_customer_inr,
    ROUND(COUNT(DISTINCT fo.order_id) /
          COUNT(DISTINCT dc.customer_id), 1)                  AS avg_orders_per_customer
FROM dim_customers          dc
LEFT JOIN fact_orders       fo  ON dc.customer_id = fo.customer_id
                                AND fo.order_status = 'Delivered'
GROUP BY dc.customer_segment
ORDER BY total_revenue_inr DESC;


-- ─────────────────────────────────────────────
-- Q2: Repeat Purchase Rate
-- (Customers who placed ≥ 2 orders)
-- ─────────────────────────────────────────────
WITH customer_order_counts AS (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS order_count
    FROM fact_orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
)
SELECT
    COUNT(*)                                                  AS customers_who_bought,
    SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END)        AS repeat_customers,
    SUM(CASE WHEN order_count = 1  THEN 1 ELSE 0 END)        AS one_time_customers,
    ROUND(SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) /
          COUNT(*) * 100, 1)                                  AS repeat_purchase_rate_pct
FROM customer_order_counts;


-- ─────────────────────────────────────────────
-- Q3: Customer Lifetime Value by Segment
-- (Total spend over 3-year period)
-- ─────────────────────────────────────────────
WITH clv AS (
    SELECT
        fo.customer_id,
        dc.customer_segment,
        SUM(fo.final_amount_inr)         AS lifetime_value_inr,
        COUNT(DISTINCT fo.order_id)      AS total_orders,
        MIN(fo.order_date)               AS first_order,
        MAX(fo.order_date)               AS last_order
    FROM fact_orders fo
    JOIN dim_customers dc ON fo.customer_id = dc.customer_id
    WHERE fo.order_status = 'Delivered'
    GROUP BY fo.customer_id, dc.customer_segment
)
SELECT
    customer_segment,
    COUNT(customer_id)                                        AS customers,
    ROUND(AVG(lifetime_value_inr), 0)                         AS avg_clv_inr,
    ROUND(MIN(lifetime_value_inr), 0)                         AS min_clv_inr,
    ROUND(MAX(lifetime_value_inr), 0)                         AS max_clv_inr,
    ROUND(AVG(total_orders), 1)                               AS avg_orders,
    ROUND(AVG(DATEDIFF(last_order, first_order)), 0)          AS avg_active_days
FROM clv
GROUP BY customer_segment
ORDER BY avg_clv_inr DESC;


-- ─────────────────────────────────────────────
-- Q4: New vs Returning Customer Revenue (by Year)
-- ─────────────────────────────────────────────
WITH first_orders AS (
    SELECT customer_id, MIN(order_date) AS first_order_date
    FROM fact_orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
),
labelled AS (
    SELECT
        fo.order_id,
        fo.customer_id,
        fo.order_date,
        fo.final_amount_inr,
        YEAR(fo.order_date) AS order_year,
        CASE
            WHEN fo.order_date = fst.first_order_date THEN 'New Customer'
            ELSE 'Returning Customer'
        END AS customer_type
    FROM fact_orders fo
    JOIN first_orders fst ON fo.customer_id = fst.customer_id
    WHERE fo.order_status = 'Delivered'
)
SELECT
    order_year,
    customer_type,
    COUNT(DISTINCT customer_id)                               AS customers,
    COUNT(DISTINCT order_id)                                  AS orders,
    ROUND(SUM(final_amount_inr), 0)                           AS revenue_inr,
    ROUND(AVG(final_amount_inr), 0)                           AS avg_order_value_inr
FROM labelled
GROUP BY order_year, customer_type
ORDER BY order_year, customer_type;


-- ─────────────────────────────────────────────
-- Q5: RFM Scoring Table
-- (Used as input for Python segmentation model)
-- Recency: days since last order (lower = better)
-- Frequency: number of orders
-- Monetary: total spend
-- ─────────────────────────────────────────────
WITH rfm_raw AS (
    SELECT
        fo.customer_id,
        dc.customer_segment,
        dc.gender,
        dc.age,
        dc.city,
        dc.tier,
        DATEDIFF('2024-12-31', MAX(fo.order_date))  AS recency_days,
        COUNT(DISTINCT fo.order_id)                 AS frequency,
        ROUND(SUM(fo.final_amount_inr), 2)          AS monetary
    FROM fact_orders   fo
    JOIN dim_customers dc ON fo.customer_id = dc.customer_id
    WHERE fo.order_status = 'Delivered'
    GROUP BY fo.customer_id, dc.customer_segment, dc.gender, dc.age, dc.city, dc.tier
),
rfm_scores AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days ASC)  AS r_score,   -- lower recency = higher score
        NTILE(5) OVER (ORDER BY frequency    DESC) AS f_score,
        NTILE(5) OVER (ORDER BY monetary     DESC) AS m_score
    FROM rfm_raw
)
SELECT
    customer_id,
    customer_segment,
    gender,
    age,
    city,
    tier,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    ROUND((r_score + f_score + m_score) / 3.0, 2)  AS rfm_composite_score
FROM rfm_scores
ORDER BY rfm_composite_score DESC;


-- ─────────────────────────────────────────────
-- Q6: Preferred Category by Customer Segment
-- ─────────────────────────────────────────────
WITH seg_cat AS (
    SELECT
        dc.customer_segment,
        dp.category_name,
        SUM(fi.line_total_inr)  AS revenue_inr,
        RANK() OVER (
            PARTITION BY dc.customer_segment
            ORDER BY SUM(fi.line_total_inr) DESC
        ) AS cat_rank
    FROM fact_order_items   fi
    JOIN fact_orders        fo ON fi.order_id   = fo.order_id
    JOIN dim_customers      dc ON fo.customer_id = dc.customer_id
    JOIN dim_products       dp ON fi.product_id  = dp.product_id
    WHERE fo.order_status = 'Delivered'
    GROUP BY dc.customer_segment, dp.category_name
)
SELECT customer_segment, category_name, ROUND(revenue_inr, 0) AS revenue_inr
FROM seg_cat
WHERE cat_rank <= 3
ORDER BY customer_segment, cat_rank;


-- ─────────────────────────────────────────────
-- Q7: Payment Method Preferences by Segment
-- ─────────────────────────────────────────────
SELECT
    dc.customer_segment,
    fo.payment_method,
    COUNT(DISTINCT fo.order_id)                               AS orders,
    ROUND(COUNT(DISTINCT fo.order_id) /
          SUM(COUNT(DISTINCT fo.order_id))
              OVER (PARTITION BY dc.customer_segment) * 100, 1) AS pct_of_segment
FROM fact_orders   fo
JOIN dim_customers dc ON fo.customer_id = dc.customer_id
WHERE fo.order_status = 'Delivered'
GROUP BY dc.customer_segment, fo.payment_method
ORDER BY dc.customer_segment, orders DESC;
