-- =============================================================
-- Zara Intelligence — Script 02: Create Tables
-- =============================================================
-- Run as: mysql -u root -p zara_intelligence < database/02_create_tables.sql
--
-- Schema follows a star schema design:
--   Dimension tables: dim_categories, dim_products, dim_stores,
--                     dim_customers, dim_discounts, dim_date
--   Fact tables:      fact_orders, fact_order_items,
--                     fact_returns, fact_inventory
-- =============================================================

USE zara_intelligence;

-- ─────────────────────────────────────────────
-- DIMENSION TABLES
-- ─────────────────────────────────────────────

CREATE TABLE dim_categories (
    category_id       VARCHAR(10)  NOT NULL,
    category_name     VARCHAR(50)  NOT NULL,
    subcategory_id    VARCHAR(10)  NOT NULL,
    subcategory_name  VARCHAR(50)  NOT NULL,
    category_code     VARCHAR(5)   NOT NULL,
    subcategory_code  VARCHAR(5)   NOT NULL,
    season_relevance  VARCHAR(20)  NOT NULL,
    PRIMARY KEY (subcategory_id),
    INDEX idx_cat_id (category_id)
) ENGINE=InnoDB COMMENT='Product category and sub-category hierarchy';


CREATE TABLE dim_products (
    product_id          VARCHAR(15)    NOT NULL,
    product_name        VARCHAR(150)   NOT NULL,
    category_id         VARCHAR(10)    NOT NULL,
    subcategory_id      VARCHAR(10)    NOT NULL,
    category_name       VARCHAR(50)    NOT NULL,
    subcategory_name    VARCHAR(50)    NOT NULL,
    retail_price_inr    DECIMAL(10,2)  NOT NULL,
    cost_price_inr      DECIMAL(10,2)  NOT NULL,
    gross_margin_pct    DECIMAL(5,2)   NOT NULL,
    season              VARCHAR(20)    NOT NULL,
    product_status      VARCHAR(15)    NOT NULL DEFAULT 'Active',
    launch_date         DATE           NULL,
    colours_available   VARCHAR(250)   NULL,
    sizes_available     VARCHAR(100)   NULL,
    is_high_return      TINYINT(1)     NOT NULL DEFAULT 0,
    is_stockout_prone   TINYINT(1)     NOT NULL DEFAULT 0,
    demand_base         INT            NOT NULL DEFAULT 50,
    PRIMARY KEY (product_id),
    INDEX idx_prod_cat    (category_id),
    INDEX idx_prod_subcat (subcategory_id),
    INDEX idx_prod_status (product_status),
    INDEX idx_prod_season (season),
    CONSTRAINT fk_prod_subcat
        FOREIGN KEY (subcategory_id) REFERENCES dim_categories(subcategory_id)
) ENGINE=InnoDB COMMENT='Product master catalogue — 500 SKUs';


CREATE TABLE dim_stores (
    store_id        VARCHAR(10)   NOT NULL,
    store_name      VARCHAR(120)  NOT NULL,
    city            VARCHAR(50)   NOT NULL,
    state           VARCHAR(50)   NOT NULL,
    city_tier       VARCHAR(10)   NOT NULL,
    store_type      VARCHAR(20)   NOT NULL,
    store_size      VARCHAR(10)   NOT NULL,
    area_sqft       INT           NULL,
    opening_date    DATE          NULL,
    is_simulated    TINYINT(1)    NOT NULL DEFAULT 1
                    COMMENT 'Always 1 — all locations are simulated',
    revenue_weight  DECIMAL(4,2)  NOT NULL DEFAULT 1.00,
    latitude        DECIMAL(9,6)  NULL,
    longitude       DECIMAL(9,6)  NULL,
    PRIMARY KEY (store_id),
    INDEX idx_store_city (city),
    INDEX idx_store_tier (city_tier)
) ENGINE=InnoDB COMMENT='25 simulated store locations across Indian cities';


CREATE TABLE dim_customers (
    customer_id         VARCHAR(12)   NOT NULL,
    full_name           VARCHAR(100)  NOT NULL,
    gender              VARCHAR(20)   NOT NULL,
    age                 INT           NOT NULL,
    city                VARCHAR(50)   NOT NULL,
    state               VARCHAR(50)   NOT NULL,
    tier                VARCHAR(10)   NOT NULL,
    email               VARCHAR(120)  NULL,
    phone               VARCHAR(20)   NULL,
    registration_date   DATE          NOT NULL,
    channel_preference  VARCHAR(20)   NOT NULL,
    customer_segment    VARCHAR(20)   NOT NULL,
    membership_tier     VARCHAR(10)   NOT NULL DEFAULT 'Bronze',
    PRIMARY KEY (customer_id),
    INDEX idx_cust_segment (customer_segment),
    INDEX idx_cust_city    (city),
    INDEX idx_cust_memtier (membership_tier)
) ENGINE=InnoDB COMMENT='5,000 synthetic customers — no real PII';


CREATE TABLE dim_discounts (
    discount_id           VARCHAR(12)   NOT NULL,
    campaign_name         VARCHAR(120)  NOT NULL,
    discount_type         VARCHAR(20)   NOT NULL,
    discount_pct          DECIMAL(5,2)  NOT NULL,
    start_date            DATE          NOT NULL,
    end_date              DATE          NOT NULL,
    applicable_category   VARCHAR(50)   NOT NULL DEFAULT 'All',
    min_purchase_inr      DECIMAL(10,2) NOT NULL DEFAULT 0,
    PRIMARY KEY (discount_id),
    INDEX idx_disc_dates (start_date, end_date),
    INDEX idx_disc_type  (discount_type)
) ENGINE=InnoDB COMMENT='36 discount campaigns across 2022-2024';


CREATE TABLE dim_date (
    date_id           DATE         NOT NULL,
    day_of_week       VARCHAR(10)  NOT NULL,
    day_num           INT          NOT NULL COMMENT '0=Monday, 6=Sunday',
    week_num          INT          NOT NULL,
    month_num         INT          NOT NULL,
    month_name        VARCHAR(10)  NOT NULL,
    quarter           INT          NOT NULL,
    year              INT          NOT NULL,
    is_weekend        TINYINT(1)   NOT NULL DEFAULT 0,
    is_festive_period TINYINT(1)   NOT NULL DEFAULT 0,
    season_label      VARCHAR(20)  NOT NULL,
    indian_event      VARCHAR(60)  NULL,
    PRIMARY KEY (date_id),
    INDEX idx_date_year    (year),
    INDEX idx_date_month   (year, month_num),
    INDEX idx_date_quarter (year, quarter)
) ENGINE=InnoDB COMMENT='Date dimension spine 2022-01-01 to 2024-12-31';


-- ─────────────────────────────────────────────
-- FACT TABLES
-- ─────────────────────────────────────────────

CREATE TABLE fact_orders (
    order_id            VARCHAR(15)    NOT NULL,
    customer_id         VARCHAR(12)    NOT NULL,
    store_id            VARCHAR(10)    NOT NULL,
    order_date          DATE           NOT NULL,
    channel             VARCHAR(10)    NOT NULL,
    payment_method      VARCHAR(20)    NOT NULL,
    order_status        VARCHAR(20)    NOT NULL,
    subtotal_inr        DECIMAL(12,2)  NOT NULL,
    discount_amount_inr DECIMAL(12,2)  NOT NULL DEFAULT 0,
    final_amount_inr    DECIMAL(12,2)  NOT NULL,
    delivery_date       DATE           NULL COMMENT 'NULL for in-store orders',
    PRIMARY KEY (order_id),
    INDEX idx_ord_customer  (customer_id),
    INDEX idx_ord_store     (store_id),
    INDEX idx_ord_date      (order_date),
    INDEX idx_ord_status    (order_status),
    INDEX idx_ord_channel   (channel),
    CONSTRAINT fk_ord_customer
        FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id),
    CONSTRAINT fk_ord_store
        FOREIGN KEY (store_id) REFERENCES dim_stores(store_id),
    CONSTRAINT fk_ord_date
        FOREIGN KEY (order_date) REFERENCES dim_date(date_id)
) ENGINE=InnoDB COMMENT='Order headers — ~43,800 orders';


CREATE TABLE fact_order_items (
    order_item_id        VARCHAR(18)    NOT NULL,
    order_id             VARCHAR(15)    NOT NULL,
    product_id           VARCHAR(15)    NOT NULL,
    quantity             INT            NOT NULL DEFAULT 1,
    unit_price_inr       DECIMAL(10,2)  NOT NULL,
    discount_id          VARCHAR(12)    NULL,
    discount_pct         DECIMAL(5,2)   NOT NULL DEFAULT 0,
    discounted_price_inr DECIMAL(10,2)  NOT NULL,
    line_total_inr       DECIMAL(12,2)  NOT NULL,
    cost_price_inr       DECIMAL(10,2)  NOT NULL,
    gross_profit_inr     DECIMAL(12,2)  NOT NULL,
    colour               VARCHAR(40)    NULL,
    size                 VARCHAR(10)    NULL,
    PRIMARY KEY (order_item_id),
    INDEX idx_item_order   (order_id),
    INDEX idx_item_product (product_id),
    INDEX idx_item_disc    (discount_id),
    CONSTRAINT fk_item_order
        FOREIGN KEY (order_id) REFERENCES fact_orders(order_id),
    CONSTRAINT fk_item_product
        FOREIGN KEY (product_id) REFERENCES dim_products(product_id),
    CONSTRAINT fk_item_discount
        FOREIGN KEY (discount_id) REFERENCES dim_discounts(discount_id)
) ENGINE=InnoDB COMMENT='Transaction line items — ~105,000 rows';


CREATE TABLE fact_returns (
    return_id           VARCHAR(15)    NOT NULL,
    order_item_id       VARCHAR(18)    NOT NULL,
    order_id            VARCHAR(15)    NOT NULL,
    product_id          VARCHAR(15)    NOT NULL,
    customer_id         VARCHAR(12)    NOT NULL,
    return_date         DATE           NOT NULL,
    return_reason       VARCHAR(30)    NOT NULL,
    return_resolution   VARCHAR(20)    NOT NULL,
    refund_amount_inr   DECIMAL(10,2)  NOT NULL,
    quantity_returned   INT            NOT NULL DEFAULT 1,
    PRIMARY KEY (return_id),
    INDEX idx_ret_item     (order_item_id),
    INDEX idx_ret_order    (order_id),
    INDEX idx_ret_product  (product_id),
    INDEX idx_ret_customer (customer_id),
    INDEX idx_ret_date     (return_date),
    CONSTRAINT fk_ret_item
        FOREIGN KEY (order_item_id) REFERENCES fact_order_items(order_item_id),
    CONSTRAINT fk_ret_order
        FOREIGN KEY (order_id) REFERENCES fact_orders(order_id),
    CONSTRAINT fk_ret_product
        FOREIGN KEY (product_id) REFERENCES dim_products(product_id),
    CONSTRAINT fk_ret_customer
        FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id)
) ENGINE=InnoDB COMMENT='Return transactions — ~6,200 rows';


CREATE TABLE fact_inventory (
    inventory_id      VARCHAR(20)   NOT NULL,
    product_id        VARCHAR(15)   NOT NULL,
    store_id          VARCHAR(10)   NOT NULL,
    snapshot_date     DATE          NOT NULL,
    opening_stock     INT           NOT NULL DEFAULT 0,
    units_sold        INT           NOT NULL DEFAULT 0,
    units_restocked   INT           NOT NULL DEFAULT 0,
    closing_stock     INT           NOT NULL DEFAULT 0,
    is_stockout       TINYINT(1)    NOT NULL DEFAULT 0,
    weeks_of_supply   DECIMAL(6,2)  NOT NULL DEFAULT 0,
    PRIMARY KEY (inventory_id),
    UNIQUE KEY uq_inv_product_store_date (product_id, store_id, snapshot_date),
    INDEX idx_inv_product (product_id),
    INDEX idx_inv_store   (store_id),
    INDEX idx_inv_date    (snapshot_date),
    INDEX idx_inv_stockout (is_stockout),
    CONSTRAINT fk_inv_product
        FOREIGN KEY (product_id) REFERENCES dim_products(product_id),
    CONSTRAINT fk_inv_store
        FOREIGN KEY (store_id) REFERENCES dim_stores(store_id)
) ENGINE=InnoDB COMMENT='Weekly inventory snapshots — ~1.96M rows';


SELECT 'All tables created successfully.' AS status;
