# Zara Intelligence — Data Dictionary

> All tables described here correspond to CSV files in `data/raw/` and MySQL tables
> in the `zara_intelligence` database.

---

## Table: dim_customers

**File**: `data/raw/customers.csv`
**Description**: One row per customer. Contains demographic and behavioural attributes.

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| customer_id | VARCHAR(12) | CUST-00001 | Primary key. Unique customer identifier |
| full_name | VARCHAR(100) | Priya Sharma | Faker-generated Indian name |
| gender | VARCHAR(20) | Female | Female / Male / Non-binary |
| age | INT | 29 | Age at registration (18–65) |
| city | VARCHAR(50) | Mumbai | Indian city |
| state | VARCHAR(50) | Maharashtra | Indian state |
| tier | VARCHAR(10) | Tier 1 | City tier classification |
| email | VARCHAR(100) | priya.sharma@email.com | Faker-generated, anonymised |
| phone | VARCHAR(15) | +91-9876543210 | Faker-generated |
| registration_date | DATE | 2021-03-15 | Date customer registered |
| channel_preference | VARCHAR(20) | Online | Online / In-store / Both |
| customer_segment | VARCHAR(20) | Loyal | RFM-based pre-assignment |
| membership_tier | VARCHAR(10) | Silver | Bronze / Silver / Gold / Platinum |

---

## Table: dim_categories

**File**: `data/raw/categories.csv`
**Description**: Product category hierarchy. Two levels: category and sub-category.

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| category_id | VARCHAR(10) | CAT-01 | Primary key |
| category_name | VARCHAR(50) | Women's Clothing | Top-level category |
| subcategory_id | VARCHAR(10) | SCAT-01 | Sub-category primary key |
| subcategory_name | VARCHAR(50) | Dresses | Sub-category name |
| category_code | VARCHAR(5) | WC | Short code used in SKU construction |
| subcategory_code | VARCHAR(5) | DRS | Short code used in SKU construction |
| season_relevance | VARCHAR(20) | Spring-Summer | Spring-Summer / Autumn-Winter / All-Season |

---

## Table: dim_products

**File**: `data/raw/products.csv`
**Description**: Product master catalogue. One row per product (not per variant).

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| product_id | VARCHAR(15) | WC-DRS-001 | Primary key. SKU format: {CatCode}-{SubcatCode}-{Seq} |
| product_name | VARCHAR(100) | Linen Midi Dress | Descriptive product name |
| category_id | VARCHAR(10) | CAT-01 | FK → dim_categories |
| subcategory_id | VARCHAR(10) | SCAT-01 | FK → dim_categories |
| category_name | VARCHAR(50) | Women's Clothing | Denormalised for query convenience |
| subcategory_name | VARCHAR(50) | Dresses | Denormalised for query convenience |
| retail_price_inr | DECIMAL(10,2) | 3999.00 | Full retail price in INR |
| cost_price_inr | DECIMAL(10,2) | 1399.65 | COGS (28–42% of retail) |
| gross_margin_pct | DECIMAL(5,2) | 65.00 | (retail - cost) / retail × 100 |
| season | VARCHAR(20) | Spring-Summer | Season tag |
| product_status | VARCHAR(15) | Active | Active / Discontinued / Clearance |
| launch_date | DATE | 2022-01-15 | Date product entered catalogue |
| colours_available | VARCHAR(200) | White, Beige, Sage Green | Comma-separated colour options |
| sizes_available | VARCHAR(100) | XS, S, M, L, XL | Comma-separated size options |
| is_high_return | BOOLEAN | 0 | 1 = elevated return rate flag |
| is_stockout_prone | BOOLEAN | 0 | 1 = frequently experiences stockouts |
| demand_base | INT | 85 | Base weekly demand units (pre-multiplier) |

---

## Table: dim_stores

**File**: `data/raw/stores.csv`
**Description**: Store master. All locations are [SIMULATED].

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| store_id | VARCHAR(10) | STORE-01 | Primary key |
| store_name | VARCHAR(100) | Zara Mumbai - Palladium | Simulated store name |
| city | VARCHAR(50) | Mumbai | City |
| state | VARCHAR(50) | Maharashtra | State |
| city_tier | VARCHAR(10) | Tier 1 | Tier 1 / Tier 2 |
| store_type | VARCHAR(20) | Mall | Mall / High-Street / Airport |
| store_size | VARCHAR(10) | Large | Large / Medium / Small |
| area_sqft | INT | 4200 | Approximate floor area |
| opening_date | DATE | 2018-03-10 | Simulated opening date |
| is_simulated | BOOLEAN | 1 | Always 1 — all locations simulated |
| revenue_weight | DECIMAL(4,2) | 1.00 | Relative revenue multiplier |
| latitude | DECIMAL(9,6) | 18.9220 | Approximate city-level coordinates |
| longitude | DECIMAL(9,6) | 72.8347 | Approximate city-level coordinates |

---

## Table: dim_discounts

**File**: `data/raw/discounts.csv`
**Description**: Discount campaigns. Each campaign applies to a set of products.

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| discount_id | VARCHAR(12) | DISC-001 | Primary key |
| campaign_name | VARCHAR(100) | Diwali Festive Sale 2022 | Descriptive campaign name |
| discount_type | VARCHAR(20) | Festive | End-of-Season / Festive / Flash Sale / Loyalty / Clearance |
| discount_pct | DECIMAL(5,2) | 20.00 | Percentage discount (10–60) |
| start_date | DATE | 2022-10-15 | Campaign start date |
| end_date | DATE | 2022-11-05 | Campaign end date |
| applicable_category | VARCHAR(50) | All | Category restriction or 'All' |
| min_purchase_inr | DECIMAL(10,2) | 2000.00 | Minimum cart value to qualify |

---

## Table: dim_date

**File**: Generated in-database (not a CSV)
**Description**: Date dimension spine from 2022-01-01 to 2024-12-31.

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| date_id | DATE | 2022-01-01 | Primary key |
| day_of_week | VARCHAR(10) | Saturday | Full weekday name |
| day_num | INT | 6 | 0=Monday … 6=Sunday |
| week_num | INT | 1 | ISO week number |
| month_num | INT | 1 | Month number (1–12) |
| month_name | VARCHAR(10) | January | Full month name |
| quarter | INT | 1 | Quarter (1–4) |
| year | INT | 2022 | Calendar year |
| is_weekend | BOOLEAN | 1 | Saturday or Sunday |
| is_festive_period | BOOLEAN | 0 | 1 = within a known Indian festive window |
| season_label | VARCHAR(20) | Winter | Spring / Summer / Monsoon / Autumn / Winter |
| indian_event | VARCHAR(50) | NULL | Named event if applicable (e.g., Diwali) |

---

## Table: fact_orders

**File**: `data/raw/orders.csv`
**Description**: Order header. One row per order transaction.

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| order_id | VARCHAR(15) | ORD-00001 | Primary key |
| customer_id | VARCHAR(12) | CUST-00001 | FK → dim_customers |
| store_id | VARCHAR(10) | STORE-01 | FK → dim_stores (online orders use nearest store) |
| order_date | DATE | 2022-03-15 | Date order was placed |
| channel | VARCHAR(10) | Online | Online / In-store |
| payment_method | VARCHAR(20) | UPI | UPI / Credit Card / Debit Card / Net Banking / Cash |
| order_status | VARCHAR(15) | Delivered | Delivered / Cancelled / Partially Returned / Fully Returned |
| subtotal_inr | DECIMAL(12,2) | 7598.00 | Sum of line item amounts before discounts |
| discount_amount_inr | DECIMAL(12,2) | 1139.70 | Total discount applied to order |
| final_amount_inr | DECIMAL(12,2) | 6458.30 | Amount customer paid |
| delivery_date | DATE | 2022-03-19 | NULL for in-store; 3–7 days after order_date for online |

---

## Table: fact_order_items

**File**: `data/raw/order_items.csv`
**Description**: Transaction line items. One row per product per order. ~100,000 rows.

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| order_item_id | VARCHAR(18) | ITEM-0000001 | Primary key |
| order_id | VARCHAR(15) | ORD-00001 | FK → fact_orders |
| product_id | VARCHAR(15) | WC-DRS-001 | FK → dim_products |
| quantity | INT | 1 | Units purchased |
| unit_price_inr | DECIMAL(10,2) | 3999.00 | Full retail price at time of purchase |
| discount_id | VARCHAR(12) | DISC-001 | FK → dim_discounts (NULL if no discount) |
| discount_pct | DECIMAL(5,2) | 20.00 | Actual discount percentage applied |
| discounted_price_inr | DECIMAL(10,2) | 3199.20 | unit_price × (1 - discount_pct/100) |
| line_total_inr | DECIMAL(12,2) | 3199.20 | discounted_price × quantity |
| cost_price_inr | DECIMAL(10,2) | 1399.65 | COGS at time of purchase |
| gross_profit_inr | DECIMAL(12,2) | 1799.55 | line_total - (cost_price × quantity) |
| colour | VARCHAR(30) | Sage Green | Colour variant selected |
| size | VARCHAR(10) | M | Size variant selected |

---

## Table: fact_returns

**File**: `data/raw/returns.csv`
**Description**: Return transactions. One row per returned item.

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| return_id | VARCHAR(15) | RET-00001 | Primary key |
| order_item_id | VARCHAR(18) | ITEM-0000001 | FK → fact_order_items |
| order_id | VARCHAR(15) | ORD-00001 | FK → fact_orders (denormalised) |
| product_id | VARCHAR(15) | WC-DRS-001 | FK → dim_products (denormalised) |
| customer_id | VARCHAR(12) | CUST-00001 | FK → dim_customers (denormalised) |
| return_date | DATE | 2022-04-05 | Within 30 days of delivery_date |
| return_reason | VARCHAR(30) | Size/Fit Issue | Categorical return reason |
| return_resolution | VARCHAR(20) | Refund | Refund / Exchange / Store Credit |
| refund_amount_inr | DECIMAL(10,2) | 3199.20 | Amount refunded (equals line_total) |
| quantity_returned | INT | 1 | Units returned |

---

## Table: fact_inventory

**File**: `data/raw/inventory.csv`
**Description**: Weekly inventory snapshot. One row per product per store per week.

| Column | Data Type | Example | Description |
|--------|-----------|---------|-------------|
| inventory_id | VARCHAR(20) | INV-00001 | Primary key |
| product_id | VARCHAR(15) | WC-DRS-001 | FK → dim_products |
| store_id | VARCHAR(10) | STORE-01 | FK → dim_stores |
| snapshot_date | DATE | 2022-01-02 | Sunday of the snapshot week |
| opening_stock | INT | 45 | Stock at start of week |
| units_sold | INT | 12 | Units sold during the week |
| units_restocked | INT | 0 | Units received from distribution |
| closing_stock | INT | 33 | opening_stock - units_sold + units_restocked |
| is_stockout | BOOLEAN | 0 | 1 if closing_stock = 0 during week |
| weeks_of_supply | DECIMAL(5,2) | 2.75 | closing_stock / avg_weekly_demand |

---

## Synthetic Data Disclaimer

This dataset was generated using the Python `Faker` library and custom stochastic
simulation logic. All names, emails, phone numbers and addresses are fictitious.
No real customer data was used. All business metrics (revenue, margins, return rates)
are calibrated to publicly available Indian fashion retail industry benchmarks and
do not represent Zara India's actual performance.

**Sources used for calibration**:
- Inditex Annual Report 2023 (public) — gross margin benchmarks
- Technopak India Fashion Report (public summary) — market size estimates
- Redseer Indian E-commerce Report (public summary) — online return rate norms
- Indian Retail Industry Association reports (public) — seasonal demand patterns
