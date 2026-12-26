# Zara Intelligence — Business Rules & Assumptions

> **Disclaimer**: All data in this project is entirely synthetic and simulated.
> It does not represent actual Zara India business performance, revenue, customer data,
> or operational metrics. Product names, prices and store locations are created for
> demonstration purposes only. Store locations marked [SIMULATED] are fictional;
> any resemblance to actual Zara India store locations is coincidental.

---

## 1. General Principles

| Rule ID | Rule | Rationale |
|---------|------|-----------|
| GEN-01 | All monetary values are in Indian Rupees (INR, ₹) | Indian market context |
| GEN-02 | Date range: 01-Jan-2022 to 31-Dec-2024 (3 full years) | Sufficient history for seasonal and trend analysis |
| GEN-03 | Random seed = 42 for all generation functions | Reproducibility |
| GEN-04 | All IDs are prefixed strings (e.g., CUST-00001) | Readable, unambiguous foreign keys |
| GEN-05 | No customer PII — names are Faker-generated Indian names | Privacy by design |

---

## 2. Customer Rules

| Rule ID | Rule | Value / Range |
|---------|------|---------------|
| CUST-01 | Total customers | 5,000 |
| CUST-02 | Age range | 18–65 years |
| CUST-03 | Gender distribution | Female 58%, Male 38%, Non-binary/Other 4% |
| CUST-04 | City distribution | Weighted by Indian urban population and store presence |
| CUST-05 | Customer segments (pre-assigned) | Champions 10%, Loyal 20%, Potential 25%, New 20%, At Risk 15%, Lost 10% |
| CUST-06 | Channel preference | Online 55%, In-store 30%, Both 15% |
| CUST-07 | Registration date | Uniformly distributed across 2021-01-01 to 2022-12-31 (pre-dates orders) |
| CUST-08 | Membership tier | Bronze (<₹20k LTV), Silver (₹20k–₹60k), Gold (₹60k–₹120k), Platinum (>₹120k) |
| CUST-09 | Purchase frequency by segment | Champions: 8–20 orders/yr, Loyal: 5–10, Potential: 3–6, New: 1–3, At Risk: 1–2, Lost: 0–1 |

---

## 3. Product Rules

| Rule ID | Rule | Value / Range |
|---------|------|---------------|
| PROD-01 | Total products in catalogue | 500 |
| PROD-02 | Category distribution | Women's 35%, Men's 25%, Kids' 15%, Accessories 12%, Footwear 8%, Home 5% |
| PROD-03 | SKU format | {CategoryCode}-{SubcatCode}-{Seq:03d} (e.g., WC-TOP-001) |
| PROD-04 | Price range by category | See Section 3.1 |
| PROD-05 | Cost price (COGS) | 28–42% of retail price depending on category |
| PROD-06 | Gross margin target | 58–72% (fast fashion industry benchmark) |
| PROD-07 | Product lifecycle status | Active 80%, Discontinued 15%, Clearance 5% |
| PROD-08 | Season tagging | Spring-Summer, Autumn-Winter, All-Season |
| PROD-09 | Sizes available | XS/S/M/L/XL/XXL for clothing; 35–42 for footwear; One Size for accessories |
| PROD-10 | Colour variants per product | 2–5 colours |
| PROD-11 | High-return products | 8% of products flagged with elevated return propensity (15–25% return rate) |
| PROD-12 | Stockout-prone products | 10% of products flagged as high-demand / low-restock |

### 3.1 Price Ranges by Category (INR)

| Category | Sub-category | Price Range (INR) |
|----------|-------------|-------------------|
| Women's Clothing | Dresses | ₹2,500 – ₹8,500 |
| Women's Clothing | Tops & Blouses | ₹1,200 – ₹4,500 |
| Women's Clothing | Trousers & Jeans | ₹2,000 – ₹6,000 |
| Women's Clothing | Outerwear | ₹5,000 – ₹15,000 |
| Men's Clothing | Shirts | ₹1,500 – ₹5,000 |
| Men's Clothing | Trousers | ₹2,000 – ₹6,500 |
| Men's Clothing | Suits & Blazers | ₹8,000 – ₹20,000 |
| Men's Clothing | Outerwear | ₹5,500 – ₹16,000 |
| Kids' Clothing | All | ₹800 – ₹3,500 |
| Accessories | Bags & Wallets | ₹1,500 – ₹8,000 |
| Accessories | Belts & Scarves | ₹600 – ₹3,000 |
| Accessories | Jewellery | ₹500 – ₹4,000 |
| Footwear | Women's | ₹2,500 – ₹9,000 |
| Footwear | Men's | ₹2,500 – ₹8,000 |
| Home | Textiles & Decor | ₹1,000 – ₹6,000 |

---

## 4. Store Rules

| Rule ID | Rule | Value |
|---------|------|-------|
| STORE-01 | Total stores | 25 |
| STORE-02 | Store types | Mall 70%, High-Street 20%, Airport 10% |
| STORE-03 | Store size categories | Large (>3,000 sqft), Medium (1,500–3,000 sqft), Small (<1,500 sqft) |
| STORE-04 | Store tier | Tier 1 cities: 12 stores, Tier 2 cities: 13 stores |
| STORE-05 | Store status | All [SIMULATED] — not verified actual Zara India locations |
| STORE-06 | Revenue weight by store size | Large: 1.0x, Medium: 0.65x, Small: 0.40x base multiplier |
| STORE-07 | Online orders | Attributed to nearest major city store for inventory purposes |

---

## 5. Order & Transaction Rules

| Rule ID | Rule | Value / Logic |
|---------|------|---------------|
| ORD-01 | Total order line items | ~100,000 |
| ORD-02 | Items per order | Poisson(λ=2.3), min 1, max 8 |
| ORD-03 | Order channel | Online 60%, In-store 40% |
| ORD-04 | Payment methods | UPI 35%, Credit Card 28%, Debit Card 18%, Net Banking 12%, Cash/Other 7% |
| ORD-05 | Order date distribution | See Section 5.1 — Seasonality Rules |
| ORD-06 | Minimum order value | ₹500 |
| ORD-07 | Quantity per line item | 1 (90%), 2 (8%), 3+ (2%) |
| ORD-08 | Order status | Delivered 88%, Cancelled 7%, Returned (partial/full) 5% |

---

## 6. Seasonality Rules (Core Business Intelligence Driver)

This section defines the demand multipliers that make the data analytically meaningful.

### 6.1 Indian Fashion Calendar Events

| Event | Months | Demand Multiplier | Affected Categories |
|-------|--------|-------------------|---------------------|
| Diwali / Festive Season | Oct, Nov | 1.8x – 2.2x | All (Women's 2.2x, Men's 1.9x) |
| New Year / Christmas | Dec | 1.4x – 1.6x | All |
| Navratri | Sep–Oct | 1.3x | Women's, Accessories |
| Eid | Variable (Apr or Mar) | 1.4x | Men's, Women's |
| Valentine's Day | Feb | 1.2x | Accessories, Women's |
| Republic Day / Sales | Jan | 1.5x (sale period) | All (clearance) |
| Summer Collection Launch | Mar–Apr | 1.3x | Women's, Kids', Footwear |
| End-of-Season Sale (Summer) | Jul | 1.6x | Summer categories |
| End-of-Season Sale (Winter) | Jan | 1.6x | Winter / Outerwear |
| Back-to-School | Jun–Jul | 1.3x | Kids' |

### 6.2 Product Season Demand Profiles

| Season Tag | Peak Months | Trough Months | Notes |
|-----------|-------------|---------------|-------|
| Spring-Summer | Mar, Apr, May, Jun | Nov, Dec, Jan | Light fabrics, bright colours |
| Autumn-Winter | Oct, Nov, Dec, Jan | May, Jun, Jul | Outerwear, knitwear, dark tones |
| All-Season | No strong peak | No strong trough | Basics, accessories, home |

### 6.3 Weekly Patterns

| Day | Demand Multiplier |
|-----|-------------------|
| Monday | 0.80x |
| Tuesday | 0.82x |
| Wednesday | 0.85x |
| Thursday | 0.88x |
| Friday | 1.10x |
| Saturday | 1.30x |
| Sunday | 1.25x |

---

## 7. Discount Rules

| Rule ID | Rule | Value |
|---------|------|-------|
| DISC-01 | Discount campaign types | End-of-Season, Festive, Flash Sale, Loyalty, Clearance |
| DISC-02 | Discount range | 10% – 60% |
| DISC-03 | End-of-Season Sale discount | 30% – 50% |
| DISC-04 | Festive discount | 15% – 30% |
| DISC-05 | Flash Sale discount | 20% – 40% |
| DISC-06 | Loyalty member discount | 10% – 15% additional |
| DISC-07 | Clearance discount | 40% – 60% |
| DISC-08 | Discount impact on demand | Each 10% discount increases demand by ~12% (price elasticity factor) |
| DISC-09 | Discount impact on margin | Directly reduces gross margin; modelled explicitly in order items |
| DISC-10 | Discount overlap | A product can have at most one campaign discount + one loyalty discount simultaneously |

---

## 8. Returns Rules

| Rule ID | Rule | Value |
|---------|------|-------|
| RET-01 | Base return rate | 6% of delivered order items |
| RET-02 | High-return product rate | 15–25% (8% of catalogue flagged) |
| RET-03 | Online return rate | 9% (higher — cannot try before buying) |
| RET-04 | In-store return rate | 3% |
| RET-05 | Return window | 30 days from delivery |
| RET-06 | Return reasons | Size/Fit Issue 40%, Quality Issue 20%, Changed Mind 25%, Damaged in Transit 10%, Wrong Item 5% |
| RET-07 | Return resolution | Refund 65%, Exchange 25%, Store Credit 10% |
| RET-08 | Refund value | Full price refund (net of original discount applied) |

---

## 9. Inventory Rules

| Rule ID | Rule | Value |
|---------|------|-------|
| INV-01 | Snapshot frequency | Weekly (every Sunday) |
| INV-02 | Opening stock per product per store | Based on store size and product popularity |
| INV-03 | Restock frequency | Bi-weekly for active products |
| INV-04 | Stockout threshold | Quantity on hand = 0 |
| INV-05 | Stockout-prone products | 10% of catalogue; restock delayed by 2–4 weeks |
| INV-06 | Safety stock level | 20% of average weekly demand |
| INV-07 | Excess inventory threshold | Stock > 150% of average weekly demand for 4+ consecutive weeks |

---

## 10. Customer Segment Behaviour Matrix

| Segment | Orders/Year | Avg Order Value (₹) | Discount Sensitivity | Return Likelihood | Channel Preference |
|---------|-------------|---------------------|---------------------|-------------------|-------------------|
| Champions | 12–20 | 8,000–15,000 | Low (buys full price) | Low (5%) | Mixed |
| Loyal | 6–10 | 5,000–10,000 | Medium | Low (6%) | Mixed |
| Potential | 3–6 | 3,000–7,000 | Medium | Medium (8%) | Online |
| New | 1–3 | 2,000–5,000 | High | Medium (9%) | Online |
| At Risk | 1–2 | 2,500–5,000 | High | High (12%) | In-store |
| Lost | 0–1 | 1,500–4,000 | Very High | High (14%) | In-store |
