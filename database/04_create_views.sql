-- =============================================================
-- Zara Intelligence — Script 04: Analytical Views
-- =============================================================
-- These views pre-join tables for use by Power BI and SQL queries.
-- Run after data is loaded: 03_load_data.sql or data_loader.py
-- =============================================================

USE zara_intelligence;


-- ─────────────────────────────────────────────
-- vw_sales_detail
-- Full denormalised transaction view — foundation for most analysis
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_sales_detail AS
SELECT
    fi.order_item_id,
    fo.order_id,
    fo.order_date,
    dd.year,
    dd.quarter,
    dd.month_num,
    dd.month_name,
    dd.day_of_week,
    dd.is_weekend,
    dd.is_festive_period,
    dd.indian_event,
    dd.season_label,
    fo.channel,
    fo.payment_method,
    fo.order_status,
    fo.delivery_date,
    -- Customer
    dc.customer_id,
    dc.full_name        AS customer_name,
    dc.gender,
    dc.age,
    dc.city             AS customer_city,
    dc.tier             AS customer_tier,
    dc.customer_segment,
    dc.membership_tier,
    -- Store
    ds.store_id,
    ds.store_name,
    ds.city             AS store_city,
    ds.city_tier        AS store_tier,
    ds.store_type,
    ds.store_size,
    -- Product
    dp.product_id,
    dp.product_name,
    dp.category_name,
    dp.subcategory_name,
    dp.season           AS product_season,
    dp.product_status,
    dp.is_high_return,
    dp.is_stockout_prone,
    -- Financials
    fi.quantity,
    fi.unit_price_inr,
    fi.discount_pct,
    fi.discounted_price_inr,
    fi.line_total_inr,
    fi.cost_price_inr,
    fi.gross_profit_inr,
    fi.colour,
    fi.size,
    -- Discount
    di.campaign_name    AS discount_campaign,
    di.discount_type
FROM fact_order_items   fi
JOIN fact_orders        fo  ON fi.order_id    = fo.order_id
JOIN dim_date           dd  ON fo.order_date  = dd.date_id
JOIN dim_customers      dc  ON fo.customer_id = dc.customer_id
JOIN dim_stores         ds  ON fo.store_id    = ds.store_id
JOIN dim_products       dp  ON fi.product_id  = dp.product_id
LEFT JOIN dim_discounts di  ON fi.discount_id = di.discount_id;


-- ─────────────────────────────────────────────
-- vw_monthly_revenue
-- Pre-aggregated monthly revenue for trend charts
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_monthly_revenue AS
SELECT
    year,
    month_num,
    month_name,
    quarter,
    SUM(line_total_inr)    AS revenue_inr,
    SUM(gross_profit_inr)  AS gross_profit_inr,
    SUM(line_total_inr - gross_profit_inr) AS cogs_inr,
    COUNT(DISTINCT order_id) AS orders,
    COUNT(order_item_id)   AS items_sold,
    ROUND(SUM(gross_profit_inr) / NULLIF(SUM(line_total_inr),0) * 100, 2) AS gross_margin_pct
FROM vw_sales_detail
WHERE order_status = 'Delivered'
GROUP BY year, month_num, month_name, quarter
ORDER BY year, month_num;


-- ─────────────────────────────────────────────
-- vw_product_performance
-- Product-level KPIs aggregated over full period
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_product_performance AS
SELECT
    dp.product_id,
    dp.product_name,
    dp.category_name,
    dp.subcategory_name,
    dp.retail_price_inr,
    dp.season           AS product_season,
    dp.product_status,
    dp.is_high_return,
    dp.is_stockout_prone,
    -- Sales metrics
    COUNT(fi.order_item_id)                             AS times_ordered,
    SUM(fi.quantity)                                    AS units_sold,
    SUM(fi.line_total_inr)                              AS total_revenue_inr,
    SUM(fi.gross_profit_inr)                            AS total_gross_profit_inr,
    ROUND(AVG(fi.discount_pct), 2)                      AS avg_discount_pct,
    ROUND(SUM(fi.gross_profit_inr)/NULLIF(SUM(fi.line_total_inr),0)*100, 2) AS realized_margin_pct,
    -- Return metrics
    COUNT(fr.return_id)                                 AS times_returned,
    ROUND(COUNT(fr.return_id)/NULLIF(COUNT(fi.order_item_id),0)*100, 2) AS return_rate_pct
FROM dim_products           dp
LEFT JOIN fact_order_items  fi  ON dp.product_id = fi.product_id
LEFT JOIN fact_orders       fo  ON fi.order_id   = fo.order_id AND fo.order_status = 'Delivered'
LEFT JOIN fact_returns      fr  ON fi.order_item_id = fr.order_item_id
GROUP BY dp.product_id, dp.product_name, dp.category_name, dp.subcategory_name,
         dp.retail_price_inr, dp.season, dp.product_status, dp.is_high_return, dp.is_stockout_prone;


-- ─────────────────────────────────────────────
-- vw_customer_summary
-- Customer-level RFM inputs and lifetime metrics
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_customer_summary AS
SELECT
    dc.customer_id,
    dc.full_name,
    dc.gender,
    dc.age,
    dc.city,
    dc.tier,
    dc.customer_segment,
    dc.membership_tier,
    dc.channel_preference,
    dc.registration_date,
    -- RFM Inputs
    MAX(fo.order_date)                                       AS last_order_date,
    DATEDIFF('2024-12-31', MAX(fo.order_date))              AS recency_days,
    COUNT(DISTINCT fo.order_id)                              AS frequency,
    SUM(fo.final_amount_inr)                                 AS monetary_value_inr,
    -- Additional metrics
    AVG(fo.final_amount_inr)                                 AS avg_order_value_inr,
    MIN(fo.order_date)                                       AS first_order_date,
    DATEDIFF(MAX(fo.order_date), MIN(fo.order_date))        AS customer_tenure_days,
    COUNT(DISTINCT fr.return_id)                             AS total_returns
FROM dim_customers          dc
LEFT JOIN fact_orders       fo  ON dc.customer_id = fo.customer_id
                                AND fo.order_status = 'Delivered'
LEFT JOIN fact_returns      fr  ON fo.order_id = fr.order_id
GROUP BY dc.customer_id, dc.full_name, dc.gender, dc.age, dc.city, dc.tier,
         dc.customer_segment, dc.membership_tier, dc.channel_preference, dc.registration_date;


-- ─────────────────────────────────────────────
-- vw_store_performance
-- Store-level revenue and order KPIs
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_store_performance AS
SELECT
    ds.store_id,
    ds.store_name,
    ds.city,
    ds.state,
    ds.city_tier,
    ds.store_type,
    ds.store_size,
    ds.revenue_weight,
    COUNT(DISTINCT fo.order_id)                              AS total_orders,
    COUNT(DISTINCT fo.customer_id)                           AS unique_customers,
    SUM(fo.final_amount_inr)                                 AS total_revenue_inr,
    SUM(fo.discount_amount_inr)                              AS total_discounts_inr,
    AVG(fo.final_amount_inr)                                 AS avg_order_value_inr,
    ROUND(SUM(fi.gross_profit_inr)/NULLIF(SUM(fi.line_total_inr),0)*100, 2) AS gross_margin_pct
FROM dim_stores             ds
LEFT JOIN fact_orders       fo  ON ds.store_id = fo.store_id
                                AND fo.order_status = 'Delivered'
LEFT JOIN fact_order_items  fi  ON fo.order_id = fi.order_id
GROUP BY ds.store_id, ds.store_name, ds.city, ds.state,
         ds.city_tier, ds.store_type, ds.store_size, ds.revenue_weight;


-- ─────────────────────────────────────────────
-- vw_inventory_health
-- Latest inventory snapshot per product per store
-- ─────────────────────────────────────────────
CREATE OR REPLACE VIEW vw_inventory_health AS
SELECT
    fi.product_id,
    dp.product_name,
    dp.category_name,
    dp.subcategory_name,
    dp.is_stockout_prone,
    fi.store_id,
    ds.city             AS store_city,
    ds.store_size,
    fi.snapshot_date    AS latest_snapshot,
    fi.closing_stock    AS current_stock,
    fi.weeks_of_supply,
    fi.is_stockout,
    -- Stockout frequency over entire period
    stockout_summary.total_stockout_weeks,
    stockout_summary.total_weeks,
    ROUND(stockout_summary.total_stockout_weeks / NULLIF(stockout_summary.total_weeks, 0) * 100, 1)
                        AS stockout_rate_pct
FROM fact_inventory fi
-- Get only the most recent snapshot per product+store
JOIN (
    SELECT product_id, store_id, MAX(snapshot_date) AS latest
    FROM fact_inventory
    GROUP BY product_id, store_id
) latest_snap ON fi.product_id = latest_snap.product_id
             AND fi.store_id   = latest_snap.store_id
             AND fi.snapshot_date = latest_snap.latest
-- Stockout history summary per product+store
JOIN (
    SELECT product_id, store_id,
           SUM(is_stockout)  AS total_stockout_weeks,
           COUNT(*)          AS total_weeks
    FROM fact_inventory
    GROUP BY product_id, store_id
) stockout_summary ON fi.product_id = stockout_summary.product_id
                   AND fi.store_id  = stockout_summary.store_id
JOIN dim_products dp ON fi.product_id = dp.product_id
JOIN dim_stores   ds ON fi.store_id   = ds.store_id;


SELECT 'All views created successfully.' AS status;
