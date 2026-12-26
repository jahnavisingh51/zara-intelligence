# Zara Intelligence — Power BI Dashboard Design Specification

## Design Language

| Element | Specification |
|---------|--------------|
| Background | `#F5F3EF` (warm off-white) |
| Primary accent | `#1A1A1A` (near-black) |
| Secondary accent | `#C9A84C` (muted gold) |
| Tertiary | `#8B7355` (warm brown) |
| Card background | `#FFFFFF` |
| Border / divider | `#E5E0D8` |
| Positive indicator | `#2D6A4F` (forest green) |
| Negative indicator | `#9B2226` (deep red) |
| Font — titles | Segoe UI Semibold, 14pt |
| Font — body | Segoe UI, 11pt |
| Font — KPI value | Segoe UI Light, 28pt |
| Font — KPI label | Segoe UI, 10pt, `#6B6B6B` |

---

## Page 1 — Executive Overview

**Purpose**: One-glance health check for C-suite. No drill-through needed.

### Layout (1280 × 720 canvas)

```
┌─────────────────────────────────────────────────────────────────┐
│  ZARA INTELLIGENCE                              [Nav buttons]    │
│  ─────────────────────────────────────────────────────────────  │
│  [Year slicer]  [Category slicer]  [City Tier slicer]           │
├──────────┬──────────┬──────────┬──────────┬──────────┬──────────┤
│ Total    │ Gross    │ Avg Order│ Return   │ Repeat   │ YoY      │
│ Revenue  │ Margin % │ Value    │ Rate %   │ Purchase │ Growth % │
│ KPI Card │ KPI Card │ KPI Card │ KPI Card │ KPI Card │ KPI Card │
├──────────┴──────────┴──────────┴──────────┴──────────┴──────────┤
│                                   │                              │
│  Revenue by Category (Bar Chart)  │  Monthly Revenue Trend       │
│  Horizontal bars, sorted desc     │  Line chart, 3 years         │
│                                   │                              │
├───────────────────────────────────┴──────────────────────────────┤
│                                   │                              │
│  Customer Segment Donut           │  Top 5 Stores (Table)        │
│  Revenue share by segment         │  Store / City / Revenue      │
│                                   │                              │
└───────────────────────────────────┴──────────────────────────────┘
```

### Visuals Detail

**KPI Cards** (6 cards, row across top):
- Total Revenue: `[KPI Revenue Display]`, subtitle `[KPI YoY Arrow]`
- Gross Margin %: `[KPI Margin Display]`
- Avg Order Value: `[KPI AOV Display]`
- Return Rate %: `[KPI Return Rate Display]`
- Repeat Purchase Rate: `[KPI Repeat Rate Display]`
- YoY Growth %: `[Revenue YoY Growth %]`, conditional format green/red

**Revenue by Category** (Clustered bar):
- Y-axis: `dim_products[category_name]`
- X-axis: `[Total Revenue]`
- Color: single color `#C9A84C`
- Data labels: on, INR Crore format
- Sort: descending by revenue

**Monthly Revenue Trend** (Line chart):
- X-axis: `dim_date[date_id]` (month granularity)
- Y-axis: `[Total Revenue]`
- Secondary line: `[Revenue LY]` (dashed, `#8B7355`)
- Legend: Current Year / Prior Year
- Zoom slider: enabled

**Customer Segment Donut**:
- Legend: `dim_customers[customer_segment]`
- Values: `[Total Revenue]`
- Colors: map each segment to PALETTE array
- Center label: total revenue

**Top 5 Stores Table**:
- Columns: Store Name | City | Revenue | Orders | Margin %
- Conditional bar on Revenue column
- Sort: Revenue descending

---

## Page 2 — Sales Performance

**Purpose**: Detailed sales analysis with drill-through to product and store level.

### Slicers (top bar)
- Year | Quarter | Month (date hierarchy slicer)
- Category | Sub-category (cascading)
- Channel (Online / In-store)
- City Tier

### Visuals

**Revenue Waterfall** (Waterfall chart):
- Breakdown: Category → Sub-category → Product
- Shows contribution and running total

**Monthly Revenue by Category** (Stacked bar):
- X: Month
- Y: Revenue stacked by category
- 36-month view with scroll

**Store Performance Map** (Filled Map / Bubble Map):
- Location: `dim_stores[latitude]` / `dim_stores[longitude]`
- Bubble size: `[Total Revenue]`
- Bubble color: `dim_stores[city_tier]` (Tier 1 dark, Tier 2 light)
- Tooltip: Store Name, Revenue, Orders, Margin %

**Store Revenue Table** (Matrix):
- Rows: City → Store Name
- Columns: 2022 / 2023 / 2024
- Values: `[Total Revenue]`
- Conditional formatting: heat scale

**Channel Comparison** (Clustered bar):
- Online vs In-store for each category
- Show Revenue + Margin % side by side

**Day-of-Week Revenue** (Column chart):
- X: Day name (sorted Mon–Sun)
- Y: Average daily revenue
- Color: Weekend = gold, Weekday = dark

---

## Page 3 — Customer Intelligence

**Purpose**: Understand who the customers are and how segments behave.

### Slicers
- Customer Segment | Membership Tier | Gender | City Tier | Year

### Visuals

**Segment Revenue Comparison** (100% Stacked Bar):
- Each bar = one year
- Stacked by customer segment
- Shows shifting segment mix over time

**RFM Scatter Plot** (Scatter chart):
- X: `rfm_segments[recency_days]`
- Y: `rfm_segments[frequency]`
- Size: `rfm_segments[monetary]`
- Color: `rfm_segments[rfm_segment]`
- Play axis: none (static)
- Tooltip: Customer ID, Segment, Spend

**Customer Demographics** (Donut + Bar combo):
- Donut: Gender split
- Bar: Age band distribution by segment

**Segment KPI Table** (Matrix):
- Rows: Customer Segment
- Columns: Customers | Avg Orders | Avg Spend | Repeat Rate | Return Rate
- Conditional bars on Avg Spend

**Cohort Retention** (Matrix heatmap):
- Rows: Acquisition Quarter
- Columns: Q+1, Q+2, Q+3, Q+4, Q+5
- Values: Retention %
- Color scale: dark = high retention

**Preferred Category by Segment** (Clustered bar):
- Shows top 2 categories per segment
- Filtered by selected segment via slicer

---

## Page 4 — Fashion & Product Trends

**Purpose**: Product catalogue performance, seasonality and colour/size trends.

### Slicers
- Category | Product Season | Product Status | Year

### Visuals

**Category Revenue Trend** (Line chart with markers):
- 6 lines, one per category
- 36-month view
- Tooltip: Month, Category, Revenue, YoY change

**Season Demand Grid** (Matrix):
- Rows: Product Season
- Columns: Month name (Jan–Dec)
- Values: `[Total Revenue]`
- Conditional color scale: yellow→dark brown

**Top 20 Products by Revenue** (Horizontal bar):
- Product name on Y
- Revenue on X
- Tooltip: Category, Margin %, Return Rate

**Colour Revenue Treemap**:
- Tiles: colour name
- Size: Revenue
- Color: based on the actual colour (approximate)
- Tooltip: Revenue, Units, Share %

**Size Distribution** (Stacked bar):
- X: Size (XS → XXL)
- Y: Units sold
- Stack: by category

**Price Band Analysis** (Column chart):
- X: Price band
- Y: Revenue
- Secondary axis: Margin %
- Trend annotation on highest-margin band

---

## Page 5 — Inventory Intelligence

**Purpose**: Stock health, stockout analysis, excess inventory detection.

### Slicers
- Category | Store | City | Date range (snapshot_date)

### Visuals

**Stockout Rate Gauge**:
- Current overall stockout rate %
- Target = 5%
- Color: green if < 5%, amber 5–10%, red > 10%

**Stockout by Category** (Horizontal bar):
- Category on Y
- Stockout Rate % on X
- Color: threshold-based

**Inventory Trend** (Area chart):
- X: snapshot_date (weekly)
- Y: Total closing stock across all stores
- Shaded area, dotted safety stock line

**Excess Inventory Table** (Table):
- Products where `avg_weeks_of_supply > 8`
- Columns: Product | Category | Avg WOS | Current Stock | Status
- Conditional format: red = critical overstock

**Stockout Events by Store** (Matrix):
- Rows: Store Name
- Columns: Category
- Values: Stockout Rate %
- Color heatmap

**Weeks of Supply Distribution** (Histogram):
- Binned distribution of WOS across all products
- Annotate safety stock and excess thresholds

---

## Page 6 — Profitability & Returns

**Purpose**: Margin analysis, discount effectiveness, return cost impact.

### Slicers
- Year | Category | Discount Type | Channel

### Visuals

**Gross Margin Waterfall** (Waterfall):
- Start: Subtotal Revenue
- Steps: − COGS, − Discounts Given, − Returns/Refunds
- End: Net Profit
- Color: positive = gold, negative = dark red

**Margin by Category** (Clustered bar — Full Price vs Discounted):
- Side-by-side bars per category
- Clear visual of margin erosion

**Discount Campaign ROI Table** (Table):
- Campaign | Type | Discount % | Revenue | Margin % | Items Sold
- Conditional bars on Revenue and Margin %
- Sort by Revenue descending

**Return Rate Analysis** (Multi-row card + bar):
- KPI cards: Overall / Online / In-store return rates
- Bar: Return rate by category
- Bar: Return reasons distribution

**High-Return Products Table** (Table):
- Filter: `is_high_return = 1`
- Columns: Product | Category | Return Rate | Refunds | Units Sold
- Alert icon if return rate > 15%

**Net Profit Trend** (Line chart):
- Monthly `[Net Profit (After Returns)]`
- Reference line at breakeven

---

## Page 7 — Demand Forecasting

**Purpose**: Forward-looking revenue projections and model comparison.

### Slicers
- Target Series (Total / Women's / Men's / Accessories)
- Model (SARIMA / ETS Recommended)

### Visuals

**Forecast Chart** (Line chart — main visual, full-width):
- X: Date (monthly, Jan 2022 – Mar 2025)
- Lines:
  - Actual Revenue (solid dark)
  - SARIMA Forecast (dashed gold)
  - ETS Forecast (dash-dot brown)
  - Confidence interval (shaded area)
- Vertical reference lines: Train/Test Split | Forecast Start
- Background shading: training (lightest), test (light), forecast (medium)

**Model Evaluation Table** (Table):
- Rows: SARIMA | ETS (HW)
- Columns: MAE (₹) | RMSE (₹) | MAPE %
- Conditional format: green = lower (better)
- Winner highlighted with gold background

**Forecast Values Table** (Table):
- Month | SARIMA Forecast | ETS Forecast | Recommended
- Format: ₹ Crore
- Recommended column: bold

**KPI Cards** (row):
- Recommended Jan 2025 forecast
- Recommended Feb 2025 forecast
- Recommended Mar 2025 forecast
- Best model (text card)

**Model Note Card** (Text visual):
```
Model Note: Prophet (Meta) could not be loaded on this environment
due to a Windows/pydantic dependency conflict. ETS Holt-Winters
Triple Exponential Smoothing is used as the equivalent additive
decomposition model. ETS outperformed SARIMA on all 4 test series
(MAPE range: 1.83% – 8.39% vs SARIMA 7.51% – 14.80%).
```

---

## Navigation

Add a **navigation pane** on the left side of every page:

| Icon | Label | Page |
|------|-------|------|
| 📊 | Executive | Page 1 |
| 💰 | Sales | Page 2 |
| 👥 | Customers | Page 3 |
| 👗 | Products | Page 4 |
| 📦 | Inventory | Page 5 |
| 📈 | Profitability | Page 6 |
| 🔮 | Forecast | Page 7 |

Use **Page Navigation buttons** (Insert → Buttons → Page Navigator) with custom icons.  
Active page button: gold background `#C9A84C`, white text.  
Inactive: white background, dark text.

---

## Theme JSON

Save as `ZaraIntelligence.json` and apply via View → Themes → Browse for themes.

```json
{
  "name": "Zara Intelligence",
  "dataColors": [
    "#1A1A1A", "#C9A84C", "#8B7355", "#D4C5A9",
    "#6B6B6B", "#E8DCC8", "#B5945A", "#4A4A4A",
    "#F0E6D3", "#7A6A55"
  ],
  "background": "#F5F3EF",
  "foreground": "#1A1A1A",
  "tableAccent": "#C9A84C",
  "visualStyles": {
    "*": {
      "*": {
        "fontFamily": [{"value": "Segoe UI"}],
        "fontSize": [{"value": 11}]
      }
    },
    "card": {
      "*": {
        "background": [{"color": {"solid": {"color": "#FFFFFF"}}}],
        "border": [{"color": {"solid": {"color": "#E5E0D8"}}, "radius": 4}]
      }
    }
  }
}
```

---

## Build Checklist

- [ ] Connect to MySQL localhost / zara_intelligence
- [ ] Import all 13 tables + 4 CSVs
- [ ] Configure all 10 relationships
- [ ] Mark dim_date as Date Table
- [ ] Add calculated columns (3)
- [ ] Create `_Measures` table
- [ ] Add all 45 DAX measures
- [ ] Apply ZaraIntelligence theme
- [ ] Build Page 1 — Executive Overview
- [ ] Build Page 2 — Sales Performance
- [ ] Build Page 3 — Customer Intelligence
- [ ] Build Page 4 — Fashion & Product Trends
- [ ] Build Page 5 — Inventory Intelligence
- [ ] Build Page 6 — Profitability & Returns
- [ ] Build Page 7 — Demand Forecasting
- [ ] Add navigation buttons all pages
- [ ] Enable drill-through: Product → detail page
- [ ] Enable drill-through: Customer → detail page
- [ ] Add disclaimer text on every page footer
- [ ] Publish / export to PDF for portfolio
