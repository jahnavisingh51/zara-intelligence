-- =============================================================
-- Zara Intelligence — Script 03: Load Data & Populate dim_date
-- =============================================================
-- Run after 02_create_tables.sql.
-- Data is loaded via Python data_loader.py (which uses LOAD DATA
-- INFILE or SQLAlchemy bulk insert).
--
-- This script handles:
--   1. dim_date population (pure SQL stored procedure)
--   2. Post-load row count verification
--   3. Referential integrity spot checks
-- =============================================================

USE zara_intelligence;

-- ─────────────────────────────────────────────────────────────
-- 1.  POPULATE dim_date (2022-01-01 to 2024-12-31)
-- ─────────────────────────────────────────────────────────────

DROP PROCEDURE IF EXISTS sp_populate_dim_date;

DELIMITER $$

CREATE PROCEDURE sp_populate_dim_date()
BEGIN
    DECLARE v_date DATE DEFAULT '2022-01-01';
    DECLARE v_end  DATE DEFAULT '2024-12-31';

    -- Clear existing data
    TRUNCATE TABLE dim_date;

    WHILE v_date <= v_end DO

        INSERT INTO dim_date (
            date_id, day_of_week, day_num, week_num,
            month_num, month_name, quarter, year,
            is_weekend, is_festive_period, season_label, indian_event
        )
        VALUES (
            v_date,
            DAYNAME(v_date),
            DAYOFWEEK(v_date),          -- 1=Sun, 2=Mon … 7=Sat (MySQL convention)
            WEEK(v_date, 3),            -- ISO week
            MONTH(v_date),
            MONTHNAME(v_date),
            QUARTER(v_date),
            YEAR(v_date),
            -- Weekend: Saturday(7) or Sunday(1) in MySQL DAYOFWEEK
            CASE WHEN DAYOFWEEK(v_date) IN (1, 7) THEN 1 ELSE 0 END,
            -- Festive periods (Indian calendar events)
            CASE
                WHEN (MONTH(v_date) = 10 AND DAY(v_date) BETWEEN 15 AND 31) THEN 1
                WHEN (MONTH(v_date) = 11 AND DAY(v_date) BETWEEN 1  AND 15) THEN 1
                WHEN (MONTH(v_date) = 12 AND DAY(v_date) BETWEEN 20 AND 31) THEN 1
                WHEN (MONTH(v_date) =  1 AND DAY(v_date) BETWEEN 1  AND 20) THEN 1
                WHEN (MONTH(v_date) =  4 AND DAY(v_date) BETWEEN 20 AND 28) THEN 1
                WHEN (MONTH(v_date) =  7 AND DAY(v_date) BETWEEN 10 AND 25) THEN 1
                ELSE 0
            END,
            -- Indian fashion season label
            CASE
                WHEN MONTH(v_date) IN (3, 4, 5)       THEN 'Spring-Summer'
                WHEN MONTH(v_date) IN (6, 7, 8)       THEN 'Monsoon'
                WHEN MONTH(v_date) IN (9, 10)          THEN 'Autumn'
                WHEN MONTH(v_date) IN (11, 12, 1, 2)  THEN 'Autumn-Winter'
                ELSE 'All-Season'
            END,
            -- Named event
            CASE
                WHEN (MONTH(v_date) = 10 AND DAY(v_date) BETWEEN 15 AND 31) THEN 'Diwali Festive'
                WHEN (MONTH(v_date) = 11 AND DAY(v_date) BETWEEN 1  AND 15) THEN 'Diwali Festive'
                WHEN (MONTH(v_date) = 12 AND DAY(v_date) BETWEEN 20 AND 31) THEN 'Christmas-New Year'
                WHEN (MONTH(v_date) =  1 AND DAY(v_date) BETWEEN 1  AND 20) THEN 'End-of-Season Sale'
                WHEN (MONTH(v_date) =  2 AND DAY(v_date) BETWEEN 10 AND 15) THEN 'Valentines Day'
                WHEN (MONTH(v_date) =  3 AND DAY(v_date) BETWEEN 1  AND 20) THEN 'Spring Collection'
                WHEN (MONTH(v_date) =  4 AND DAY(v_date) BETWEEN 20 AND 28) THEN 'Eid'
                WHEN (MONTH(v_date) =  7 AND DAY(v_date) BETWEEN 10 AND 25) THEN 'End-of-Season Sale'
                WHEN (MONTH(v_date) =  9 AND DAY(v_date) BETWEEN 25 AND 30) THEN 'Navratri'
                WHEN (MONTH(v_date) = 10 AND DAY(v_date) BETWEEN 1  AND 14) THEN 'Navratri'
                ELSE NULL
            END
        );

        SET v_date = DATE_ADD(v_date, INTERVAL 1 DAY);
    END WHILE;

    SELECT CONCAT('dim_date populated: ', COUNT(*), ' rows') AS status FROM dim_date;
END$$

DELIMITER ;

-- Execute the procedure
CALL sp_populate_dim_date();


-- ─────────────────────────────────────────────────────────────
-- 2.  POST-LOAD ROW COUNT VERIFICATION
--     (Run after Python loader has completed)
-- ─────────────────────────────────────────────────────────────

-- Call this after running data_loader.py
-- mysql -u root -p zara_intelligence -e "CALL sp_verify_row_counts();"

DROP PROCEDURE IF EXISTS sp_verify_row_counts;

DELIMITER $$

CREATE PROCEDURE sp_verify_row_counts()
BEGIN
    SELECT 'dim_categories'  AS table_name, COUNT(*) AS row_count, '21+'   AS expected FROM dim_categories
    UNION ALL
    SELECT 'dim_products',    COUNT(*), '500'     FROM dim_products
    UNION ALL
    SELECT 'dim_stores',      COUNT(*), '25'      FROM dim_stores
    UNION ALL
    SELECT 'dim_customers',   COUNT(*), '5000'    FROM dim_customers
    UNION ALL
    SELECT 'dim_discounts',   COUNT(*), '36'      FROM dim_discounts
    UNION ALL
    SELECT 'dim_date',        COUNT(*), '1095'    FROM dim_date
    UNION ALL
    SELECT 'fact_orders',     COUNT(*), '43000+'  FROM fact_orders
    UNION ALL
    SELECT 'fact_order_items',COUNT(*), '100000+' FROM fact_order_items
    UNION ALL
    SELECT 'fact_returns',    COUNT(*), '6000+'   FROM fact_returns
    UNION ALL
    SELECT 'fact_inventory',  COUNT(*), '1000000+' FROM fact_inventory;
END$$

DELIMITER ;


-- ─────────────────────────────────────────────────────────────
-- 3.  REFERENTIAL INTEGRITY SPOT CHECKS
-- ─────────────────────────────────────────────────────────────

DROP PROCEDURE IF EXISTS sp_check_integrity;

DELIMITER $$

CREATE PROCEDURE sp_check_integrity()
BEGIN
    -- Orphaned orders (customer not in dim_customers)
    SELECT 'Orphaned orders - customer' AS check_name,
           COUNT(*) AS violations
    FROM fact_orders o
    LEFT JOIN dim_customers c ON o.customer_id = c.customer_id
    WHERE c.customer_id IS NULL

    UNION ALL

    -- Orphaned items (order not in fact_orders)
    SELECT 'Orphaned items - order',
           COUNT(*)
    FROM fact_order_items i
    LEFT JOIN fact_orders o ON i.order_id = o.order_id
    WHERE o.order_id IS NULL

    UNION ALL

    -- Orphaned returns (item not in fact_order_items)
    SELECT 'Orphaned returns - item',
           COUNT(*)
    FROM fact_returns r
    LEFT JOIN fact_order_items i ON r.order_item_id = i.order_item_id
    WHERE i.order_item_id IS NULL

    UNION ALL

    -- Returns before delivery date
    SELECT 'Returns before delivery date',
           COUNT(*)
    FROM fact_returns r
    JOIN fact_orders o ON r.order_id = o.order_id
    WHERE o.delivery_date IS NOT NULL
      AND r.return_date < o.delivery_date

    UNION ALL

    -- Negative gross profit
    SELECT 'Negative gross profit items',
           COUNT(*)
    FROM fact_order_items
    WHERE gross_profit_inr < -1

    UNION ALL

    -- Zero quantity items
    SELECT 'Zero quantity items',
           COUNT(*)
    FROM fact_order_items
    WHERE quantity <= 0;

END$$

DELIMITER ;

SELECT 'Script 03 complete — dim_date populated, verification procedures ready.' AS status;
SELECT 'Next: run  python src/data_loader.py  then  CALL sp_verify_row_counts();' AS next_step;
