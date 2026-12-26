-- =============================================================
-- Zara Intelligence — Inventory Intelligence Queries
-- Business Questions:
--   • Which products experience excess inventory?
--   • Which products / stores have frequent stockouts?
--   • What is weeks-of-supply distribution?
-- =============================================================

USE zara_intelligence;

-- ─────────────────────────────────────────────
-- Q1: Current Stockout Summary (latest snapshot)
-- ─────────────────────────────────────────────
WITH latest AS (
    SELECT product_id, store_id, MAX(snapshot_date) AS latest_date
    FROM fact_inventory
    GROUP BY product_id, store_id
)
SELECT
    dp.category_name,
    COUNT(DISTINCT CONCAT(fi.product_id, fi.store_id))        AS product_store_combos,
    SUM(fi.is_stockout)                                       AS stockouts,
    ROUND(SUM(fi.is_stockout) /
          COUNT(DISTINCT CONCAT(fi.product_id, fi.store_id)) * 100, 1)
                                                              AS stockout_rate_pct
FROM fact_inventory fi
JOIN latest         lt ON fi.product_id = lt.product_id
                       AND fi.store_id  = lt.store_id
                       AND fi.snapshot_date = lt.latest_date
JOIN dim_products   dp ON fi.product_id = dp.product_id
GROUP BY dp.category_name
ORDER BY stockout_rate_pct DESC;


-- ─────────────────────────────────────────────
-- Q2: Most Stockout-Prone Products
-- (by historical stockout frequency)
-- ─────────────────────────────────────────────
SELECT
    fi.product_id,
    dp.product_name,
    dp.category_name,
    dp.is_stockout_prone,
    COUNT(*)                                                  AS total_weekly_snapshots,
    SUM(fi.is_stockout)                                       AS stockout_weeks,
    ROUND(SUM(fi.is_stockout) / COUNT(*) * 100, 1)           AS stockout_rate_pct,
    ROUND(AVG(fi.weeks_of_supply), 2)                         AS avg_weeks_of_supply
FROM fact_inventory fi
JOIN dim_products   dp ON fi.product_id = dp.product_id
GROUP BY fi.product_id, dp.product_name, dp.category_name, dp.is_stockout_prone
HAVING total_weekly_snapshots >= 50
ORDER BY stockout_rate_pct DESC
LIMIT 25;


-- ─────────────────────────────────────────────
-- Q3: Excess Inventory — Products with Persistent Overstock
-- (Closing stock > 150% of avg weekly demand for 4+ consecutive weeks)
-- Uses a simplified proxy: avg weeks_of_supply > 8
-- ─────────────────────────────────────────────
SELECT
    fi.product_id,
    dp.product_name,
    dp.category_name,
    dp.product_status,
    COUNT(*)                                                  AS snapshots,
    ROUND(AVG(fi.closing_stock), 0)                           AS avg_closing_stock,
    ROUND(AVG(fi.weeks_of_supply), 1)                         AS avg_weeks_of_supply,
    ROUND(MAX(fi.closing_stock), 0)                           AS peak_stock,
    SUM(CASE WHEN fi.weeks_of_supply > 8 THEN 1 ELSE 0 END)  AS overstock_weeks
FROM fact_inventory fi
JOIN dim_products   dp ON fi.product_id = dp.product_id
GROUP BY fi.product_id, dp.product_name, dp.category_name, dp.product_status
HAVING avg_weeks_of_supply > 6
ORDER BY avg_weeks_of_supply DESC
LIMIT 25;


-- ─────────────────────────────────────────────
-- Q4: Stockout Events by Store
-- ─────────────────────────────────────────────
SELECT
    ds.store_id,
    ds.store_name,
    ds.city,
    ds.store_size,
    COUNT(*)                                                  AS total_snapshots,
    SUM(fi.is_stockout)                                       AS stockout_events,
    ROUND(SUM(fi.is_stockout) / COUNT(*) * 100, 1)           AS stockout_rate_pct
FROM fact_inventory fi
JOIN dim_stores     ds ON fi.store_id = ds.store_id
GROUP BY ds.store_id, ds.store_name, ds.city, ds.store_size
ORDER BY stockout_rate_pct DESC;


-- ─────────────────────────────────────────────
-- Q5: Weekly Inventory Trend for a Specific Product
-- (Example: top-selling Women's Dress)
-- ─────────────────────────────────────────────
SELECT
    fi.snapshot_date,
    SUM(fi.opening_stock)                                     AS total_opening,
    SUM(fi.units_sold)                                        AS total_units_sold,
    SUM(fi.units_restocked)                                   AS total_restocked,
    SUM(fi.closing_stock)                                     AS total_closing,
    SUM(fi.is_stockout)                                       AS stores_in_stockout
FROM fact_inventory fi
JOIN (
    -- Pick the highest-revenue product as example
    SELECT fi2.product_id
    FROM fact_order_items fi2
    JOIN fact_orders fo2 ON fi2.order_id = fo2.order_id
    WHERE fo2.order_status = 'Delivered'
    GROUP BY fi2.product_id
    ORDER BY SUM(fi2.line_total_inr) DESC
    LIMIT 1
) top_prod ON fi.product_id = top_prod.product_id
GROUP BY fi.snapshot_date
ORDER BY fi.snapshot_date;
