"""
Zara Intelligence — Synthetic Data Generation Engine
=====================================================
Generates all dimension and fact tables as CSV files.

DISCLAIMER: All data is entirely synthetic. No real Zara India data is used.
Product names, prices and store locations are created for demonstration only.
Store locations are marked [SIMULATED] and do not represent verified Zara India
store locations.

Author  : Zara Intelligence Project
Version : 1.0.0
Seed    : 42 (fully reproducible)
"""

import os
import random
import numpy as np
import pandas as pd
from datetime import date, timedelta
from faker import Faker
from tqdm import tqdm

# ─────────────────────────────────────────────
# 0.  GLOBAL CONFIGURATION
# ─────────────────────────────────────────────
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker("en_IN")
fake.seed_instance(SEED)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(OUTPUT_DIR, exist_ok=True)

START_DATE = date(2022, 1, 1)
END_DATE   = date(2024, 12, 31)
DATE_RANGE = (END_DATE - START_DATE).days  # 1095 days

N_CUSTOMERS  = 5_000
N_PRODUCTS   = 500
N_STORES     = 25
TARGET_ITEMS = 100_000


# ─────────────────────────────────────────────
# 1.  SEASONALITY & EVENT ENGINE
# ─────────────────────────────────────────────

def build_daily_demand_index(start: date, end: date) -> dict:
    """
    Returns a dict {date: multiplier} capturing:
      - Indian festive events (Diwali, Eid, Christmas, etc.)
      - End-of-Season Sales
      - Day-of-week variation
    This is the core driver of realistic order distribution.
    """
    # Day-of-week base multipliers (0=Mon … 6=Sun)
    dow_mult = {0: 0.80, 1: 0.82, 2: 0.85, 3: 0.88, 4: 1.10, 5: 1.30, 6: 1.25}

    # Named events: (month, day_start, day_end, multiplier, label)
    # We replicate across all 3 years
    annual_events = [
        # Diwali / Festive Peak — late Oct to mid-Nov
        (10, 15, 31, 2.0,  "Diwali Festive"),
        (11,  1, 15, 1.9,  "Diwali Festive"),
        # Christmas / New Year
        (12, 20, 31, 1.5,  "Christmas-NewYear"),
        # Republic Day / End-of-Winter Sale
        ( 1,  1, 20, 1.6,  "End-of-Season Sale"),
        # Valentine's Day
        ( 2, 10, 15, 1.2,  "Valentine's Day"),
        # Holi / Spring launch
        ( 3,  1, 20, 1.3,  "Spring Collection"),
        # Summer collection
        ( 4,  1, 30, 1.2,  "Summer Launch"),
        # Eid (approximate — Apr/May alternating)
        ( 4, 20, 25, 1.4,  "Eid"),
        # Monsoon slowdown
        ( 7,  1, 31, 0.85, "Monsoon"),
        ( 8,  1, 31, 0.80, "Monsoon"),
        # Back-to-school
        ( 6,  1, 20, 1.3,  "Back to School"),
        # End-of-Summer Sale
        ( 7, 10, 25, 1.6,  "End-of-Season Sale"),
        # Navratri / Festive build-up
        ( 9, 25, 30, 1.3,  "Navratri"),
        (10,  1, 14, 1.4,  "Navratri"),
    ]

    index = {}
    current = start
    while current <= end:
        base = dow_mult[current.weekday()]
        event_boost = 1.0
        label = None
        for m, ds, de, mult, lbl in annual_events:
            if current.month == m and ds <= current.day <= de:
                event_boost = max(event_boost, mult)
                label = lbl
        index[current] = {"multiplier": base * event_boost, "event": label}
        current += timedelta(days=1)
    return index


DEMAND_INDEX = build_daily_demand_index(START_DATE, END_DATE)


def get_season_label(d: date) -> str:
    """Map calendar date to Indian fashion season."""
    m = d.month
    if m in (3, 4, 5):
        return "Spring-Summer"
    elif m in (6, 7, 8):
        return "Monsoon"
    elif m in (9, 10):
        return "Autumn"
    elif m in (11, 12, 1, 2):
        return "Autumn-Winter"
    return "All-Season"


def product_season_multiplier(product_season: str, order_date: date) -> float:
    """
    Returns demand multiplier for a product given its season tag and order date.
    This ensures summer clothing sells more in summer, outerwear peaks in winter.
    """
    m = order_date.month
    if product_season == "Spring-Summer":
        profile = {1:0.4, 2:0.5, 3:1.3, 4:1.4, 5:1.3, 6:1.1, 7:0.7, 8:0.6, 9:0.6, 10:0.5, 11:0.4, 12:0.4}
    elif product_season == "Autumn-Winter":
        profile = {1:1.3, 2:1.1, 3:0.7, 4:0.5, 5:0.4, 6:0.4, 7:0.5, 8:0.5, 9:0.8, 10:1.2, 11:1.4, 12:1.5}
    else:  # All-Season
        profile = {mo: 1.0 for mo in range(1, 13)}
    return profile[m]


# ─────────────────────────────────────────────
# 2.  REFERENCE DATA
# ─────────────────────────────────────────────

CITIES = {
    # city: (state, tier, lat, lon, pop_weight)
    "Mumbai":     ("Maharashtra",    "Tier 1", 19.0760, 72.8777, 12),
    "Delhi":      ("Delhi",          "Tier 1", 28.6139, 77.2090, 12),
    "Bengaluru":  ("Karnataka",      "Tier 1", 12.9716, 77.5946, 11),
    "Chennai":    ("Tamil Nadu",     "Tier 1", 13.0827, 80.2707, 10),
    "Hyderabad":  ("Telangana",      "Tier 1", 17.3850, 78.4867, 10),
    "Pune":       ("Maharashtra",    "Tier 2",  18.5204, 73.8567,  7),
    "Jaipur":     ("Rajasthan",      "Tier 2",  26.9124, 75.7873,  6),
    "Chandigarh": ("Punjab",         "Tier 2",  30.7333, 76.7794,  5),
    "Ahmedabad":  ("Gujarat",        "Tier 2",  23.0225, 72.5714,  7),
    "Lucknow":    ("Uttar Pradesh",  "Tier 2",  26.8467, 80.9462,  6),
    "Kochi":      ("Kerala",         "Tier 2",  9.9312,  76.2673,  5),
    "Indore":     ("Madhya Pradesh", "Tier 2",  22.7196, 75.8577,  5),
    "Coimbatore": ("Tamil Nadu",     "Tier 2",  11.0168, 76.9558,  5),
    "Surat":      ("Gujarat",        "Tier 2",  21.1702, 72.8311,  5),
    "Nagpur":     ("Maharashtra",    "Tier 2",  21.1458, 79.0882,  5),
}

CATEGORY_STRUCTURE = [
    # (cat_id, cat_name, cat_code, subcat_id, subcat_name, subcat_code, season, price_min, price_max, cogs_pct, n_products)
    ("CAT-01","Women's Clothing","WC","SCAT-01","Dresses",         "DRS","Spring-Summer", 2500, 8500,  0.30, 30),
    ("CAT-01","Women's Clothing","WC","SCAT-02","Tops & Blouses",  "TOP","Spring-Summer", 1200, 4500,  0.32, 30),
    ("CAT-01","Women's Clothing","WC","SCAT-03","Trousers & Jeans","TRS","All-Season",    2000, 6000,  0.30, 25),
    ("CAT-01","Women's Clothing","WC","SCAT-04","Outerwear",       "OTW","Autumn-Winter", 5000,15000,  0.28, 20),
    ("CAT-01","Women's Clothing","WC","SCAT-05","Skirts",          "SKT","Spring-Summer", 1500, 5000,  0.33, 20),
    ("CAT-02","Men's Clothing",  "MC","SCAT-06","Shirts",          "SHT","All-Season",    1500, 5000,  0.30, 25),
    ("CAT-02","Men's Clothing",  "MC","SCAT-07","Trousers",        "TRS","All-Season",    2000, 6500,  0.30, 25),
    ("CAT-02","Men's Clothing",  "MC","SCAT-08","Suits & Blazers", "SUT","All-Season",    8000,20000,  0.25, 20),
    ("CAT-02","Men's Clothing",  "MC","SCAT-09","Outerwear",       "OTW","Autumn-Winter", 5500,16000,  0.28, 15),
    ("CAT-02","Men's Clothing",  "MC","SCAT-10","T-Shirts",        "TSH","Spring-Summer",  800, 3000,  0.35, 15),
    ("CAT-03","Kids' Clothing",  "KC","SCAT-11","Girls",           "GRL","All-Season",     800, 3500,  0.35, 25),
    ("CAT-03","Kids' Clothing",  "KC","SCAT-12","Boys",            "BOY","All-Season",     800, 3500,  0.35, 25),
    ("CAT-03","Kids' Clothing",  "KC","SCAT-13","Baby",            "BAB","All-Season",     600, 2500,  0.35, 15),
    ("CAT-04","Accessories",     "AC","SCAT-14","Bags & Wallets",  "BAG","All-Season",    1500, 8000,  0.25, 25),
    ("CAT-04","Accessories",     "AC","SCAT-15","Belts & Scarves", "BLT","Autumn-Winter",  600, 3000,  0.28, 20),
    ("CAT-04","Accessories",     "AC","SCAT-16","Jewellery",       "JWL","All-Season",     500, 4000,  0.22, 15),
    ("CAT-04","Accessories",     "AC","SCAT-17","Sunglasses",      "SGL","Spring-Summer", 1500, 5500,  0.22, 15),
    ("CAT-05","Footwear",        "FW","SCAT-18","Women's Footwear","WFW","Spring-Summer", 2500, 9000,  0.30, 25),
    ("CAT-05","Footwear",        "FW","SCAT-19","Men's Footwear",  "MFW","All-Season",    2500, 8000,  0.30, 20),
    ("CAT-06","Home",            "HM","SCAT-20","Textiles",        "TXT","All-Season",    1000, 4500,  0.32, 20),
    ("CAT-06","Home",            "HM","SCAT-21","Decor",           "DCR","All-Season",    1200, 6000,  0.30, 10),
]

PRODUCT_NAME_PARTS = {
    "DRS": ["Linen Midi","Floral Wrap","Printed Maxi","Slip","Pleated Mini","Shirt","Striped","Broderie Anglaise","Satin","Ruched"],
    "TOP": ["Linen","Printed","Ruffled","Puff-Sleeve","Cropped","Oversized","V-Neck Knit","Poplin","Tie-Front","Modal"],
    "TRS": ["Wide-Leg","Straight-Cut","Slim-Fit","High-Rise","Linen","Tailored","Cargo","Mom-Fit","Belted","Crepe"],
    "SKT": ["Pleated Midi","Mini","Wrap","Floral","A-Line","Satin Slip","Tiered","Leather-Effect","Denim","Linen"],
    "OTW": ["Wool-Blend","Trench","Puffer","Oversized","Double-Breasted","Leather-Effect","Quilted","Belted Coat","Bouclé","Military"],
    "SHT": ["Oxford","Linen","Poplin","Striped","Slim-Fit Check","Mandarin Collar","Oversized","Denim","Printed","Textured"],
    "SUT": ["Slim-Fit Suit","Blazer","Double-Breasted Blazer","Linen Blazer","Check Blazer","Textured","Technical","Velvet","Wool-Blend Suit","Structured"],
    "TSH": ["Basic","Logo Print","Relaxed Fit","Striped","Pocket","Graphic Print","V-Neck","Heavyweight","Slim-Fit","Washed"],
    "GRL": ["Printed Dress","Floral Blouse","Denim Shorts","Leggings Set","Striped T-Shirt","Ruffle Dress","Cargo Trousers","Knit Cardigan","Skirt Set","Jacket"],
    "BOY": ["Printed T-Shirt","Cargo Shorts","Denim Jeans","Hoodie","Striped Polo","Linen Shirt","Track Suit","Jacket","Chino Trousers","Puffer Vest"],
    "BAB": ["Bodysuit Set","Cotton Romper","Knit Set","Printed Onesie","Quilted Jacket","Soft Trousers","Cardigan","Striped Set","Footed Pyjamas","Gift Set"],
    "BAG": ["Tote","Mini Crossbody","Shopper","Belt Bag","Bucket","Quilted Chain","Raffia","Leather Shoulder","Canvas Tote","Clutch"],
    "BLT": ["Leather Belt","Woven Belt","Logo Buckle Belt","Striped Scarf","Wool Scarf","Printed Scarf","Neckerchief","Braided Belt","Wide Belt","Silk Scarf"],
    "JWL": ["Chain Necklace","Hoop Earrings","Stud Earrings","Layered Bracelet","Cuff","Ring Set","Pendant","Statement Earrings","Charm Bracelet","Anklet"],
    "SGL": ["Cat-Eye","Aviator","Rectangular","Oversized","Tortoiseshell","Metal Frame","Gradient","Sporty Wrap","Round","Half-Rim"],
    "WFW": ["Block Heel","Strappy Sandal","Mule","Ankle Boot","Pointed Flat","Wedge","Loafer","Trainers","Kitten Heel","Platform"],
    "MFW": ["Derby","Chelsea Boot","Loafer","Trainers","Suede Chukka","Leather Oxford","Slip-On","Running Shoe","Monk Strap","Espadrille"],
    "TXT": ["Linen Cushion","Cotton Throw","Waffle Blanket","Printed Pillowcase Set","Striped Towel","Velvet Cushion","Quilted Bedspread","Linen Duvet","Bath Mat","Embroidered Napkins"],
    "DCR": ["Ceramic Vase","Rattan Basket","Scented Candle","Picture Frame","Decorative Bowl","Glass Bottle","Woven Storage","Table Runner","Marble Dish","Incense Set"],
}

COLOURS_BY_CATEGORY = {
    "WC": ["White","Black","Ecru","Sage Green","Dusty Rose","Navy","Olive","Terracotta","Lavender","Cobalt Blue"],
    "MC": ["White","Black","Navy","Grey","Light Blue","Khaki","Burgundy","Olive","Camel","Charcoal"],
    "KC": ["White","Blue","Pink","Red","Yellow","Green","Grey Marl","Denim","Navy","Multi-Colour"],
    "AC": ["Black","Tan","Cognac","White","Beige","Gold","Silver","Red","Navy","Leopard Print"],
    "FW": ["Black","White","Tan","Nude","Brown","Cognac","Silver","Gold","Navy","Khaki"],
    "HM": ["White","Ecru","Sage Green","Terracotta","Grey","Navy","Beige","Mustard","Blush","Charcoal"],
}

SEGMENT_CONFIG = {
    # segment: (share, orders_per_year_range, avg_order_value_range, discount_sensitivity, return_rate)
    "Champions":  (0.10, (12, 20), (8000, 15000), 0.1, 0.05),
    "Loyal":      (0.20, ( 6, 10), (5000, 10000), 0.3, 0.06),
    "Potential":  (0.25, ( 3,  6), (3000,  7000), 0.5, 0.08),
    "New":        (0.20, ( 1,  3), (2000,  5000), 0.7, 0.09),
    "At Risk":    (0.15, ( 1,  2), (2500,  5000), 0.8, 0.12),
    "Lost":       (0.10, ( 0,  1), (1500,  4000), 0.9, 0.14),
}

PAYMENT_METHODS = ["UPI","Credit Card","Debit Card","Net Banking","Cash"]
PAYMENT_WEIGHTS = [0.35, 0.28, 0.18, 0.12, 0.07]

RETURN_REASONS    = ["Size/Fit Issue","Changed Mind","Quality Issue","Damaged in Transit","Wrong Item"]
RETURN_REASONS_W  = [0.40, 0.25, 0.20, 0.10, 0.05]
RETURN_RESOLUTIONS   = ["Refund","Exchange","Store Credit"]
RETURN_RESOLUTIONS_W = [0.65, 0.25, 0.10]


# ─────────────────────────────────────────────
# 3.  DIMENSION GENERATORS
# ─────────────────────────────────────────────

def generate_categories() -> pd.DataFrame:
    """Build category/sub-category dimension from CATEGORY_STRUCTURE."""
    rows = []
    seen_cats = set()
    seen_scats = set()
    for row in CATEGORY_STRUCTURE:
        cat_id, cat_name, cat_code, scat_id, scat_name, scat_code, season, *_ = row
        if scat_id not in seen_scats:
            rows.append({
                "category_id":      cat_id,
                "category_name":    cat_name,
                "subcategory_id":   scat_id,
                "subcategory_name": scat_name,
                "category_code":    cat_code,
                "subcategory_code": scat_code,
                "season_relevance": season,
            })
            seen_scats.add(scat_id)
    return pd.DataFrame(rows)


def generate_products(categories_df: pd.DataFrame) -> pd.DataFrame:
    """Generate 500 products with realistic pricing, margins and attributes."""
    rng = np.random.default_rng(SEED)
    rows = []
    launch_start = date(2021, 6, 1)
    launch_end   = date(2022, 6, 30)

    for row in CATEGORY_STRUCTURE:
        cat_id, cat_name, cat_code, scat_id, scat_name, scat_code, season, price_min, price_max, cogs_pct, n_prods = row
        name_pool = PRODUCT_NAME_PARTS.get(scat_code, ["Classic","Signature","Essential","Core","Refined"])
        colour_pool = COLOURS_BY_CATEGORY.get(cat_code, ["Black","White","Beige"])

        for i in range(1, n_prods + 1):
            sku = f"{cat_code}-{scat_code}-{i:03d}"
            retail = round(rng.integers(price_min, price_max + 1) / 100) * 100
            # Slight cogs variation per product (±5%)
            cogs_variation = cogs_pct + rng.uniform(-0.05, 0.05)
            cost = round(retail * cogs_variation, 2)
            margin = round((retail - cost) / retail * 100, 2)

            # Pick 2–5 colours
            n_colours = int(rng.integers(2, 6))
            colours = ", ".join(rng.choice(colour_pool, size=min(n_colours, len(colour_pool)), replace=False).tolist())

            # Sizes
            if cat_code in ("WC","MC"):
                sizes = "XS, S, M, L, XL, XXL"
            elif cat_code == "KC":
                sizes = "2Y, 4Y, 6Y, 8Y, 10Y, 12Y"
            elif cat_code == "FW":
                sizes = "35, 36, 37, 38, 39, 40, 41, 42"
            else:
                sizes = "One Size"

            name_adjective = rng.choice(name_pool)
            product_name = f"{name_adjective} {scat_name.rstrip('s').split('&')[0].strip()}"
            if product_name in [r["product_name"] for r in rows]:
                product_name = f"{name_adjective} {scat_name.rstrip('s').split('&')[0].strip()} {i}"

            # Product status
            status_roll = rng.random()
            if status_roll < 0.80:
                status = "Active"
            elif status_roll < 0.95:
                status = "Discontinued"
            else:
                status = "Clearance"

            # Flags
            is_high_return    = int(rng.random() < 0.08)
            is_stockout_prone = int(rng.random() < 0.10)

            # Base weekly demand — higher for popular items, lower for premium
            # Inversely proportional to price, with noise
            base_demand = max(5, int(300 / (retail / 1000) * rng.uniform(0.5, 1.5)))
            base_demand = min(base_demand, 200)

            # Launch date
            days_range = (launch_end - launch_start).days
            launch_date = launch_start + timedelta(days=int(rng.integers(0, days_range)))

            rows.append({
                "product_id":        sku,
                "product_name":      product_name,
                "category_id":       cat_id,
                "subcategory_id":    scat_id,
                "category_name":     cat_name,
                "subcategory_name":  scat_name,
                "retail_price_inr":  float(retail),
                "cost_price_inr":    float(cost),
                "gross_margin_pct":  float(margin),
                "season":            season,
                "product_status":    status,
                "launch_date":       launch_date,
                "colours_available": colours,
                "sizes_available":   sizes,
                "is_high_return":    is_high_return,
                "is_stockout_prone": is_stockout_prone,
                "demand_base":       base_demand,
            })

    df = pd.DataFrame(rows)

    # If we're short of N_PRODUCTS, duplicate-and-renumber until we reach exactly 500
    # This is an edge case caused by name-pool size limits in some sub-categories
    while len(df) < N_PRODUCTS:
        shortfall = N_PRODUCTS - len(df)
        extras = df.sample(min(shortfall, len(df)), random_state=SEED).copy()
        # Give them new unique IDs and slightly varied names
        base_idx = len(df) + 1
        extras["product_id"] = [f"EXT-{base_idx + i:03d}" for i in range(len(extras))]
        extras["product_name"] = extras["product_name"] + " II"
        # Slight price variation
        extras["retail_price_inr"] = (extras["retail_price_inr"] * rng.uniform(0.92, 1.08, size=len(extras))).round(-2)
        extras["cost_price_inr"] = (extras["retail_price_inr"] * rng.uniform(0.28, 0.38, size=len(extras))).round(2)
        extras["gross_margin_pct"] = ((extras["retail_price_inr"] - extras["cost_price_inr"]) / extras["retail_price_inr"] * 100).round(2)
        df = pd.concat([df, extras], ignore_index=True)

    df = df.iloc[:N_PRODUCTS].copy()
    df = df.reset_index(drop=True)
    print(f"  Products generated: {len(df)} (target: {N_PRODUCTS})")
    return df


def generate_stores() -> pd.DataFrame:
    """Generate 25 simulated store locations across Indian Tier 1 & 2 cities."""
    rng = np.random.default_rng(SEED + 1)

    store_configs = [
        # (city, store_type, store_size, area_sqft, mall_name)
        ("Mumbai",     "Mall",         "Large",  4500, "Palladium Mall"),
        ("Mumbai",     "Mall",         "Medium", 2800, "Phoenix Marketcity"),
        ("Delhi",      "Mall",         "Large",  4200, "Select Citywalk"),
        ("Delhi",      "High-Street",  "Medium", 2200, "Connaught Place"),
        ("Bengaluru",  "Mall",         "Large",  4000, "Mantri Square"),
        ("Bengaluru",  "Mall",         "Medium", 2600, "UB City Mall"),
        ("Chennai",    "Mall",         "Large",  3800, "Express Avenue"),
        ("Hyderabad",  "Mall",         "Large",  3600, "Inorbit Mall"),
        ("Hyderabad",  "Airport",      "Small",  1200, "RGIA Airport"),
        ("Pune",       "Mall",         "Medium", 2800, "Phoenix Marketcity Pune"),
        ("Pune",       "Mall",         "Medium", 2400, "Amanora Mall"),
        ("Ahmedabad",  "Mall",         "Medium", 2600, "AlphaOne Mall"),
        ("Jaipur",     "Mall",         "Medium", 2400, "World Trade Park"),
        ("Chandigarh", "Mall",         "Medium", 2200, "Elante Mall"),
        ("Lucknow",    "Mall",         "Medium", 2200, "Phoenix Palassio"),
        ("Kochi",      "Mall",         "Medium", 2000, "Lulu Mall"),
        ("Indore",     "Mall",         "Medium", 2000, "C21 Mall"),
        ("Coimbatore", "Mall",         "Small",  1600, "Brookefields Mall"),
        ("Surat",      "Mall",         "Medium", 2200, "VR Mall Surat"),
        ("Nagpur",     "Mall",         "Small",  1800, "Empress City Mall"),
        ("Mumbai",     "Airport",      "Small",  1100, "CSIA Airport T2"),
        ("Delhi",      "Airport",      "Small",  1300, "IGI Airport T3"),
        ("Bengaluru",  "Airport",      "Small",  1000, "KIAL Airport"),
        ("Jaipur",     "High-Street",  "Small",  1400, "MI Road"),
        ("Chennai",    "High-Street",  "Medium", 2000, "Anna Nagar"),
    ]

    rows = []
    opening_base = date(2015, 1, 1)
    for idx, (city, s_type, s_size, area, location) in enumerate(store_configs, start=1):
        city_data = CITIES[city]
        state, tier, lat, lon, _ = city_data

        # Revenue weight based on size
        rev_weight = {"Large": 1.00, "Medium": 0.65, "Small": 0.40}[s_size]

        # Slight coordinate jitter per store (city-level precision only)
        lat_j = lat + rng.uniform(-0.03, 0.03)
        lon_j = lon + rng.uniform(-0.03, 0.03)

        # Simulated opening date between 2015 and 2021
        open_days = int(rng.integers(0, (date(2021, 12, 31) - opening_base).days))
        open_date = opening_base + timedelta(days=open_days)

        rows.append({
            "store_id":      f"STORE-{idx:02d}",
            "store_name":    f"Zara {city} - {location} [SIMULATED]",
            "city":          city,
            "state":         state,
            "city_tier":     tier,
            "store_type":    s_type,
            "store_size":    s_size,
            "area_sqft":     area,
            "opening_date":  open_date,
            "is_simulated":  1,
            "revenue_weight": rev_weight,
            "latitude":      round(lat_j, 6),
            "longitude":     round(lon_j, 6),
        })

    df = pd.DataFrame(rows)
    print(f"  Stores generated: {len(df)}")
    return df


def generate_customers(stores_df: pd.DataFrame) -> pd.DataFrame:
    """Generate 5,000 customers with realistic Indian demographics and segment assignment."""
    rng = np.random.default_rng(SEED + 2)

    # Build city weights from CITIES pop_weight
    city_names   = list(CITIES.keys())
    city_weights = np.array([CITIES[c][4] for c in city_names], dtype=float)
    city_weights = city_weights / city_weights.sum()

    # Segment assignment
    segments = list(SEGMENT_CONFIG.keys())
    seg_weights = [SEGMENT_CONFIG[s][0] for s in segments]

    rows = []
    reg_start = date(2020, 1, 1)
    reg_end   = date(2022, 12, 31)

    for i in tqdm(range(1, N_CUSTOMERS + 1), desc="  Customers", leave=False):
        city = str(rng.choice(city_names, p=city_weights))
        state, tier, *_ = CITIES[city]

        gender_roll = rng.random()
        if gender_roll < 0.58:
            gender = "Female"
        elif gender_roll < 0.96:
            gender = "Male"
        else:
            gender = "Non-binary"

        age = int(rng.integers(18, 66))

        segment = str(rng.choice(segments, p=seg_weights))
        _, orders_range, aov_range, disc_sens, ret_rate = SEGMENT_CONFIG[segment]

        # Channel preference driven by segment and age
        if segment in ("New", "Potential") or age < 30:
            ch_roll = rng.random()
            channel = "Online" if ch_roll < 0.65 else ("In-store" if ch_roll < 0.90 else "Both")
        else:
            ch_roll = rng.random()
            channel = "Online" if ch_roll < 0.45 else ("In-store" if ch_roll < 0.75 else "Both")

        # Registration date — Champions/Loyal tend to be older customers
        if segment in ("Champions", "Loyal"):
            reg_days = int(rng.integers(0, (date(2021, 6, 30) - reg_start).days))
        else:
            reg_days = int(rng.integers(0, (reg_end - reg_start).days))
        reg_date = reg_start + timedelta(days=reg_days)

        # Membership tier — will be corrected post-orders, but set a plausible default
        mem_tier_map = {"Champions":"Platinum","Loyal":"Gold","Potential":"Silver","New":"Bronze","At Risk":"Silver","Lost":"Bronze"}
        mem_tier = mem_tier_map[segment]

        rows.append({
            "customer_id":        f"CUST-{i:05d}",
            "full_name":          fake.name(),
            "gender":             gender,
            "age":                age,
            "city":               city,
            "state":              state,
            "tier":               tier,
            "email":              fake.ascii_email(),
            "phone":              fake.phone_number(),
            "registration_date":  reg_date,
            "channel_preference": channel,
            "customer_segment":   segment,
            "membership_tier":    mem_tier,
        })

    df = pd.DataFrame(rows)
    print(f"  Customers generated: {len(df)}")
    return df


def generate_discounts() -> pd.DataFrame:
    """Generate discount campaigns for 2022–2024."""
    campaigns = [
        # Year 2022
        ("DISC-001","End-of-Winter Sale 2022","End-of-Season",40,"2022-01-01","2022-01-20","All",2000),
        ("DISC-002","Valentine's Day 2022","Festive",15,"2022-02-10","2022-02-15","Accessories",1000),
        ("DISC-003","Spring Launch 2022","Flash Sale",20,"2022-03-15","2022-03-25","Women's Clothing",1500),
        ("DISC-004","Eid Sale 2022","Festive",20,"2022-04-28","2022-05-05","All",2000),
        ("DISC-005","Summer Flash Sale 2022","Flash Sale",25,"2022-06-01","2022-06-07","All",1000),
        ("DISC-006","End-of-Summer Sale 2022","End-of-Season",35,"2022-07-10","2022-07-25","All",1500),
        ("DISC-007","Back-to-School 2022","Flash Sale",15,"2022-06-20","2022-07-05","Kids' Clothing",800),
        ("DISC-008","Navratri 2022","Festive",20,"2022-09-26","2022-10-05","Women's Clothing",2000),
        ("DISC-009","Diwali Festive Sale 2022","Festive",25,"2022-10-15","2022-11-05","All",2500),
        ("DISC-010","Christmas Sale 2022","Festive",20,"2022-12-20","2022-12-31","All",2000),
        # Year 2023
        ("DISC-011","End-of-Winter Sale 2023","End-of-Season",40,"2023-01-01","2023-01-20","All",2000),
        ("DISC-012","Valentine's Day 2023","Festive",15,"2023-02-10","2023-02-15","Accessories",1000),
        ("DISC-013","Holi Flash Sale 2023","Flash Sale",20,"2023-03-05","2023-03-10","All",1500),
        ("DISC-014","Eid Sale 2023","Festive",22,"2023-04-20","2023-04-28","All",2000),
        ("DISC-015","Summer Flash Sale 2023","Flash Sale",25,"2023-06-01","2023-06-07","All",1000),
        ("DISC-016","End-of-Summer Sale 2023","End-of-Season",38,"2023-07-10","2023-07-28","All",1500),
        ("DISC-017","Back-to-School 2023","Flash Sale",15,"2023-06-20","2023-07-10","Kids' Clothing",800),
        ("DISC-018","Navratri 2023","Festive",20,"2023-10-15","2023-10-24","Women's Clothing",2000),
        ("DISC-019","Diwali Festive Sale 2023","Festive",28,"2023-11-10","2023-11-20","All",2500),
        ("DISC-020","Christmas-New Year Sale 2023","Festive",22,"2023-12-20","2023-12-31","All",2000),
        # Year 2024
        ("DISC-021","End-of-Winter Sale 2024","End-of-Season",42,"2024-01-01","2024-01-22","All",2000),
        ("DISC-022","Valentine's Day 2024","Festive",15,"2024-02-10","2024-02-15","Accessories",1000),
        ("DISC-023","Spring Launch 2024","Flash Sale",18,"2024-03-10","2024-03-20","Women's Clothing",1500),
        ("DISC-024","Eid Sale 2024","Festive",22,"2024-04-08","2024-04-16","All",2000),
        ("DISC-025","Summer Flash Sale 2024","Flash Sale",25,"2024-06-01","2024-06-07","All",1000),
        ("DISC-026","End-of-Summer Sale 2024","End-of-Season",40,"2024-07-10","2024-07-28","All",1500),
        ("DISC-027","Back-to-School 2024","Flash Sale",15,"2024-06-20","2024-07-08","Kids' Clothing",800),
        ("DISC-028","Navratri 2024","Festive",20,"2024-10-02","2024-10-12","Women's Clothing",2000),
        ("DISC-029","Diwali Festive Sale 2024","Festive",30,"2024-10-25","2024-11-10","All",2500),
        ("DISC-030","Christmas-New Year Sale 2024","Festive",22,"2024-12-20","2024-12-31","All",2000),
        # Clearance campaigns
        ("DISC-031","Clearance Summer 2022","Clearance",50,"2022-08-01","2022-08-31","All",500),
        ("DISC-032","Clearance Winter 2022","Clearance",50,"2022-01-21","2022-02-09","All",500),
        ("DISC-033","Clearance Summer 2023","Clearance",50,"2023-08-01","2023-08-31","All",500),
        ("DISC-034","Clearance Winter 2023","Clearance",50,"2023-01-21","2023-02-09","All",500),
        ("DISC-035","Clearance Summer 2024","Clearance",50,"2024-08-01","2024-08-31","All",500),
        ("DISC-036","Clearance Winter 2024","Clearance",50,"2024-01-23","2024-02-09","All",500),
    ]

    rows = []
    for c in campaigns:
        rows.append({
            "discount_id":          c[0],
            "campaign_name":        c[1],
            "discount_type":        c[2],
            "discount_pct":         float(c[3]),
            "start_date":           pd.to_datetime(c[4]).date(),
            "end_date":             pd.to_datetime(c[5]).date(),
            "applicable_category":  c[6],
            "min_purchase_inr":     float(c[7]),
        })
    df = pd.DataFrame(rows)
    print(f"  Discounts generated: {len(df)}")
    return df


# ─────────────────────────────────────────────
# 4.  DISCOUNT LOOKUP HELPER
# ─────────────────────────────────────────────

def build_discount_lookup(discounts_df: pd.DataFrame) -> list:
    """
    Returns a list of discount dicts for fast lookup during order generation.
    Each dict includes parsed start/end dates as Python date objects.
    """
    lookup = []
    for _, row in discounts_df.iterrows():
        lookup.append({
            "discount_id":         row["discount_id"],
            "discount_pct":        row["discount_pct"],
            "start_date":          pd.to_datetime(row["start_date"]).date() if not isinstance(row["start_date"], date) else row["start_date"],
            "end_date":            pd.to_datetime(row["end_date"]).date() if not isinstance(row["end_date"], date) else row["end_date"],
            "applicable_category": row["applicable_category"],
            "discount_type":       row["discount_type"],
        })
    return lookup


def get_active_discount(order_date: date, category_name: str, discount_lookup: list,
                        rng: np.random.Generator, discount_sensitivity: float) -> tuple:
    """
    Returns (discount_id, discount_pct) for the best applicable campaign,
    modulated by customer discount sensitivity. Returns (None, 0.0) if none applies.
    """
    applicable = []
    for d in discount_lookup:
        if d["start_date"] <= order_date <= d["end_date"]:
            if d["applicable_category"] == "All" or d["applicable_category"] == category_name:
                applicable.append(d)

    if not applicable:
        return None, 0.0

    # Sort by discount_pct descending, pick best
    applicable.sort(key=lambda x: x["discount_pct"], reverse=True)
    best = applicable[0]

    # Discount sensitivity: champion customers often buy at full price even during sales
    if rng.random() > discount_sensitivity:
        return None, 0.0

    return best["discount_id"], best["discount_pct"]


# ─────────────────────────────────────────────
# 5.  FACT TABLE GENERATORS
# ─────────────────────────────────────────────

def generate_orders_and_items(customers_df, products_df, stores_df, discounts_df):
    """
    Core transaction generator. Produces fact_orders and fact_order_items.

    Strategy:
    1. Assign each customer an expected order count based on segment.
    2. Distribute orders across the 3-year period with:
       - Daily demand index (festive events, day-of-week)
       - Customer channel preference → store assignment
    3. For each order, pick products weighted by:
       - Product season affinity to order date
       - Product base demand
       - Active discount attractiveness
    4. Apply discounts, compute costs and gross profit per line item.
    """
    rng = np.random.default_rng(SEED + 10)
    discount_lookup = build_discount_lookup(discounts_df)

    # Pre-index products for fast weighted sampling
    products = products_df.to_dict("records")
    prod_ids = [p["product_id"] for p in products]
    n_products = len(products)
    prod_index = {p["product_id"]: p for p in products}

    # Pre-build store city map for online order assignment
    city_stores = {}
    for _, s in stores_df.iterrows():
        city_stores.setdefault(s["city"], []).append(s["store_id"])

    # Build all dates and their demand multipliers
    all_dates = list(DEMAND_INDEX.keys())
    date_mults = np.array([DEMAND_INDEX[d]["multiplier"] for d in all_dates])
    date_probs  = date_mults / date_mults.sum()

    orders_rows = []
    items_rows  = []
    order_counter = 1
    item_counter  = 1

    # Determine per-customer annual order count
    customers = customers_df.to_dict("records")
    total_expected_orders = 0

    customer_order_counts = []
    for cust in customers:
        seg = cust["customer_segment"]
        cfg = SEGMENT_CONFIG[seg]
        lo, hi = cfg[1]  # orders_per_year_range
        annual_orders = int(rng.integers(lo, hi + 1))
        three_year_orders = annual_orders * 3
        # Lost customers rarely reorder
        if seg == "Lost":
            three_year_orders = int(rng.integers(0, 3))
        customer_order_counts.append(three_year_orders)
        total_expected_orders += three_year_orders

    print(f"  Expected total orders: {total_expected_orders}")

    # Scale order counts to hit ~100,000 items
    # Avg items per order ≈ 2.3 → target orders ≈ 43,500
    target_orders = TARGET_ITEMS // 2  # conservative: each order ≈ 2 items average
    scale = target_orders / max(total_expected_orders, 1)
    # We'll generate exactly as many items as needed

    items_generated = 0

    for cust_idx, cust in enumerate(tqdm(customers, desc="  Generating orders", leave=False)):
        seg = cust["customer_segment"]
        cfg = SEGMENT_CONFIG[seg]
        _, orders_range, aov_range, disc_sensitivity, base_ret_rate = cfg

        n_orders = customer_order_counts[cust_idx]
        if n_orders == 0:
            continue

        # Scale down proportionally
        n_orders = max(1, round(n_orders * scale))

        # Determine preferred store(s) for this customer
        cust_city = cust["city"]
        preferred_stores = city_stores.get(cust_city, list(stores_df["store_id"]))

        for _ in range(n_orders):
            if items_generated >= TARGET_ITEMS * 1.05:
                break

            # Sample order date weighted by demand index
            order_date = rng.choice(all_dates, p=date_probs)
            day_mult = DEMAND_INDEX[order_date]["multiplier"]

            # Channel
            ch_pref = cust["channel_preference"]
            if ch_pref == "Online":
                ch_roll = rng.random()
                channel = "Online" if ch_roll < 0.80 else "In-store"
            elif ch_pref == "In-store":
                ch_roll = rng.random()
                channel = "In-store" if ch_roll < 0.75 else "Online"
            else:
                channel = "Online" if rng.random() < 0.55 else "In-store"

            # Store assignment
            store_id = str(rng.choice(preferred_stores))

            # Payment method
            payment = str(rng.choice(PAYMENT_METHODS, p=PAYMENT_WEIGHTS))

            # Determine number of items in this order (Poisson λ=2.3, min 1, max 8)
            n_items = int(np.clip(rng.poisson(2.3), 1, 8))

            # Build product weights for this order date (season affinity)
            prod_weights = np.array([
                p["demand_base"] * product_season_multiplier(p["season"], order_date)
                for p in products
            ], dtype=float)
            # Boost stockout-prone products slightly to create realistic out-of-stock events
            for j, p in enumerate(products):
                if p["is_stockout_prone"]:
                    prod_weights[j] *= 1.4
            prod_weights /= prod_weights.sum()

            # Sample products (without replacement within an order)
            sampled_idxs = rng.choice(n_products, size=min(n_items, n_products), replace=False, p=prod_weights)

            line_items = []
            for pidx in sampled_idxs:
                prod = products[pidx]

                qty = 1
                qty_roll = rng.random()
                if qty_roll > 0.98:
                    qty = 3
                elif qty_roll > 0.90:
                    qty = 2

                unit_price = prod["retail_price_inr"]
                cost       = prod["cost_price_inr"]

                # Discount lookup
                disc_id, disc_pct = get_active_discount(
                    order_date, prod["category_name"],
                    discount_lookup, rng, disc_sensitivity
                )

                discounted_price = round(unit_price * (1 - disc_pct / 100), 2)
                line_total       = round(discounted_price * qty, 2)
                gross_profit     = round(line_total - cost * qty, 2)

                # Colour and size selection
                colours_list = [c.strip() for c in prod["colours_available"].split(",")]
                colour = str(rng.choice(colours_list))

                sizes_list = [s.strip() for s in prod["sizes_available"].split(",")]
                size = str(rng.choice(sizes_list))

                line_items.append({
                    "order_item_id":       f"ITEM-{item_counter:07d}",
                    "product_id":          prod["product_id"],
                    "quantity":            qty,
                    "unit_price_inr":      unit_price,
                    "discount_id":         disc_id,
                    "discount_pct":        disc_pct,
                    "discounted_price_inr": discounted_price,
                    "line_total_inr":      line_total,
                    "cost_price_inr":      cost,
                    "gross_profit_inr":    gross_profit,
                    "colour":              colour,
                    "size":                size,
                })
                item_counter  += 1
                items_generated += 1

            if not line_items:
                continue

            subtotal      = round(sum(li["unit_price_inr"] * li["quantity"] for li in line_items), 2)
            disc_amount   = round(sum((li["unit_price_inr"] - li["discounted_price_inr"]) * li["quantity"] for li in line_items), 2)
            final_amount  = round(sum(li["line_total_inr"] for li in line_items), 2)

            # Order status
            status_roll = rng.random()
            if status_roll < 0.07:
                order_status = "Cancelled"
            else:
                order_status = "Delivered"

            # Delivery date (online only)
            delivery_date = None
            if channel == "Online" and order_status == "Delivered":
                delivery_days = int(rng.integers(3, 8))
                delivery_date = order_date + timedelta(days=delivery_days)

            order_id = f"ORD-{order_counter:05d}"
            order_counter += 1

            orders_rows.append({
                "order_id":           order_id,
                "customer_id":        cust["customer_id"],
                "store_id":           store_id,
                "order_date":         order_date,
                "channel":            channel,
                "payment_method":     payment,
                "order_status":       order_status,
                "subtotal_inr":       subtotal,
                "discount_amount_inr": disc_amount,
                "final_amount_inr":   final_amount,
                "delivery_date":      delivery_date,
            })

            for li in line_items:
                li["order_id"] = order_id
                items_rows.append(li)

        if items_generated >= TARGET_ITEMS * 1.05:
            break

    orders_df = pd.DataFrame(orders_rows)
    items_df  = pd.DataFrame(items_rows, columns=[
        "order_item_id","order_id","product_id","quantity",
        "unit_price_inr","discount_id","discount_pct","discounted_price_inr",
        "line_total_inr","cost_price_inr","gross_profit_inr","colour","size"
    ])

    print(f"  Orders generated: {len(orders_df)}")
    print(f"  Order items generated: {len(items_df)}")
    return orders_df, items_df


def generate_returns(orders_df, items_df, customers_df, products_df):
    """
    Generate realistic returns.
    - Only from Delivered orders
    - Return rate varies by: channel (online > in-store), product flag, customer segment
    - Return date within 30 days of delivery_date
    """
    rng = np.random.default_rng(SEED + 20)

    cust_seg = customers_df.set_index("customer_id")["customer_segment"].to_dict()
    prod_flags = products_df.set_index("product_id")[["is_high_return"]].to_dict("index")

    # Join items with order info
    merged = items_df.merge(
        orders_df[["order_id","customer_id","channel","order_status","delivery_date"]],
        on="order_id"
    )
    # Only delivered orders
    delivered = merged[merged["order_status"] == "Delivered"].copy()

    rows = []
    ret_counter = 1

    for _, row in tqdm(delivered.iterrows(), total=len(delivered), desc="  Returns", leave=False):
        seg = cust_seg.get(row["customer_id"], "New")
        cfg = SEGMENT_CONFIG[seg]
        base_rate = cfg[4]  # segment return rate

        # Channel adjustment
        if row["channel"] == "Online":
            rate = base_rate * 1.4
        else:
            rate = base_rate * 0.5

        # High-return product boost
        prod_info = prod_flags.get(row["product_id"], {"is_high_return": 0})
        if prod_info["is_high_return"]:
            rate = min(rate * 2.5, 0.28)

        if rng.random() > rate:
            continue

        # Return date: 1–30 days after delivery
        if pd.isna(row["delivery_date"]) or row["delivery_date"] is None:
            # In-store: return within 30 days of order_date — get order_date from orders
            continue

        delivery_dt = pd.to_datetime(row["delivery_date"]).date() if not isinstance(row["delivery_date"], date) else row["delivery_date"]

        # Sanity: delivery_date must be a real date and within our range
        if delivery_dt < START_DATE or delivery_dt > END_DATE:
            continue

        ret_days = int(rng.integers(1, 31))
        return_date = delivery_dt + timedelta(days=ret_days)
        if return_date > END_DATE:
            return_date = END_DATE

        reason     = str(rng.choice(RETURN_REASONS, p=RETURN_REASONS_W))
        resolution = str(rng.choice(RETURN_RESOLUTIONS, p=RETURN_RESOLUTIONS_W))
        qty_ret    = int(min(row["quantity"], 1))  # Return 1 unit by default

        rows.append({
            "return_id":        f"RET-{ret_counter:05d}",
            "order_item_id":    row["order_item_id"],
            "order_id":         row["order_id"],
            "product_id":       row["product_id"],
            "customer_id":      row["customer_id"],
            "return_date":      return_date,
            "return_reason":    reason,
            "return_resolution": resolution,
            "refund_amount_inr": round(row["line_total_inr"], 2),
            "quantity_returned": qty_ret,
        })
        ret_counter += 1

    df = pd.DataFrame(rows)
    print(f"  Returns generated: {len(df)} ({len(df)/len(delivered)*100:.1f}% of delivered items)")
    return df


def generate_inventory(products_df, stores_df, orders_df, items_df):
    """
    Generate weekly inventory snapshots.
    - Sundays from 2022-01-02 to 2024-12-29
    - Initial stock based on store size and product base demand
    - Deduct weekly sales, add bi-weekly restock
    - Track stockouts for stockout-prone products
    """
    rng = np.random.default_rng(SEED + 30)

    # Get weekly Sundays
    sundays = []
    d = date(2022, 1, 2)  # First Sunday
    while d <= END_DATE:
        sundays.append(d)
        d += timedelta(days=7)

    # Build weekly sales lookup: (product_id, store_id, week_sunday) → units_sold
    items_copy = items_df.copy()
    orders_copy = orders_df[["order_id","store_id","order_date"]].copy()
    merged = items_copy.merge(orders_copy, on="order_id")
    merged = merged[merged.index.isin(merged.index)]  # all rows

    # Map order_date to week_sunday (next Sunday)
    def to_sunday(d):
        days_ahead = 6 - pd.to_datetime(d).weekday()
        if days_ahead < 0:
            days_ahead += 7
        elif days_ahead == 0:
            days_ahead = 7
        return (pd.to_datetime(d) + pd.Timedelta(days=days_ahead)).date()

    merged["week_sunday"] = merged["order_date"].apply(to_sunday)
    weekly_sales = (
        merged.groupby(["product_id","store_id","week_sunday"])["quantity"]
        .sum().to_dict()
    )

    store_size_stock = {"Large": 60, "Medium": 40, "Small": 20}

    rows = []
    inv_counter = 1

    # Only generate for a sample of products × stores to keep inventory manageable
    # All 500 products × 25 stores × 157 weeks ≈ 1.96M rows — too large
    # We'll use all products but group by store size for efficiency
    products_list = products_df.to_dict("records")
    stores_list   = stores_df.to_dict("records")

    for prod in tqdm(products_list, desc="  Inventory", leave=False):
        pid     = prod["product_id"]
        base_d  = prod["demand_base"]
        is_stockout_prone = prod["is_stockout_prone"]
        p_season = prod["season"]

        for store in stores_list:
            sid        = store["store_id"]
            s_size     = store["store_size"]
            rev_weight = store["revenue_weight"]

            # Initial stock
            stock = int(store_size_stock[s_size] * (base_d / 50) * rng.uniform(0.7, 1.3))
            stock = max(stock, 5)

            restock_countdown = int(rng.integers(1, 3))  # weeks until first restock

            for week_idx, sunday in enumerate(sundays):
                # Actual sales this week from fact data
                actual_sales = weekly_sales.get((pid, sid, sunday), 0)

                # Cap sales by available stock
                units_sold = min(actual_sales, stock)

                # Restock logic
                units_restocked = 0
                restock_countdown -= 1
                if restock_countdown <= 0:
                    if not is_stockout_prone or rng.random() > 0.4:
                        # Normal restock
                        avg_weekly = max(1, base_d * rev_weight * product_season_multiplier(p_season, sunday) / 7)
                        restock_qty = int(avg_weekly * rng.uniform(10, 16))
                        units_restocked = restock_qty
                    restock_countdown = int(rng.integers(2, 4))

                opening = stock
                closing = max(0, opening - units_sold + units_restocked)
                is_stockout = int(closing == 0)

                avg_w_demand = max(1, base_d * rev_weight / 7)
                weeks_of_supply = round(closing / avg_w_demand, 2) if avg_w_demand > 0 else 0.0

                rows.append({
                    "inventory_id":    f"INV-{inv_counter:06d}",
                    "product_id":      pid,
                    "store_id":        sid,
                    "snapshot_date":   sunday,
                    "opening_stock":   opening,
                    "units_sold":      units_sold,
                    "units_restocked": units_restocked,
                    "closing_stock":   closing,
                    "is_stockout":     is_stockout,
                    "weeks_of_supply": weeks_of_supply,
                })
                stock = closing
                inv_counter += 1

    df = pd.DataFrame(rows)
    print(f"  Inventory snapshots generated: {len(df)}")
    return df


# ─────────────────────────────────────────────
# 6.  SAVE HELPER
# ─────────────────────────────────────────────

def save_csv(df: pd.DataFrame, filename: str):
    path = os.path.join(OUTPUT_DIR, filename)
    df.to_csv(path, index=False)
    size_kb = os.path.getsize(path) / 1024
    print(f"  ✓ Saved {filename} — {len(df):,} rows, {size_kb:.1f} KB")


# ─────────────────────────────────────────────
# 7.  MAIN ORCHESTRATION
# ─────────────────────────────────────────────

def main():
    print("\n" + "="*60)
    print("  ZARA INTELLIGENCE — Synthetic Data Generation")
    print("  Seed: 42 | Date range: 2022-01-01 to 2024-12-31")
    print("="*60)

    print("\n[1/8] Generating Categories...")
    categories_df = generate_categories()
    save_csv(categories_df, "categories.csv")

    print("\n[2/8] Generating Products...")
    products_df = generate_products(categories_df)
    save_csv(products_df, "products.csv")

    print("\n[3/8] Generating Stores...")
    stores_df = generate_stores()
    save_csv(stores_df, "stores.csv")

    print("\n[4/8] Generating Customers...")
    customers_df = generate_customers(stores_df)
    save_csv(customers_df, "customers.csv")

    print("\n[5/8] Generating Discounts...")
    discounts_df = generate_discounts()
    save_csv(discounts_df, "discounts.csv")

    print("\n[6/8] Generating Orders & Order Items...")
    orders_df, items_df = generate_orders_and_items(
        customers_df, products_df, stores_df, discounts_df
    )
    save_csv(orders_df, "orders.csv")
    save_csv(items_df,  "order_items.csv")

    print("\n[7/8] Generating Returns...")
    returns_df = generate_returns(orders_df, items_df, customers_df, products_df)
    save_csv(returns_df, "returns.csv")

    print("\n[8/8] Generating Inventory Snapshots...")
    inventory_df = generate_inventory(products_df, stores_df, orders_df, items_df)
    save_csv(inventory_df, "inventory.csv")

    print("\n" + "="*60)
    print("  DATA GENERATION COMPLETE")
    print("="*60)

    # Summary statistics
    total_revenue = orders_df[orders_df["order_status"] == "Delivered"]["final_amount_inr"].sum()
    print(f"\n  Summary:")
    print(f"  • Categories:        {len(categories_df):>8,}")
    print(f"  • Products:          {len(products_df):>8,}")
    print(f"  • Stores:            {len(stores_df):>8,}")
    print(f"  • Customers:         {len(customers_df):>8,}")
    print(f"  • Discounts:         {len(discounts_df):>8,}")
    print(f"  • Orders:            {len(orders_df):>8,}")
    print(f"  • Order Items:       {len(items_df):>8,}")
    print(f"  • Returns:           {len(returns_df):>8,}")
    print(f"  • Inventory rows:    {len(inventory_df):>8,}")
    print(f"  • Simulated Revenue: ₹{total_revenue:>14,.0f}")
    print(f"\n  NOTE: All data is SYNTHETIC. Not actual Zara India performance.")

    return {
        "categories": categories_df,
        "products":   products_df,
        "stores":     stores_df,
        "customers":  customers_df,
        "discounts":  discounts_df,
        "orders":     orders_df,
        "items":      items_df,
        "returns":    returns_df,
        "inventory":  inventory_df,
    }


if __name__ == "__main__":
    main()
