"""
Data schemas for all e-commerce entities.
Defines field names, types, and validation rules.
"""
from dataclasses import dataclass, field
from typing import List, Optional

# Event types and their interaction weights
EVENT_WEIGHTS = {
    "view":       1.0,
    "click":      2.0,
    "search":     1.5,
    "wishlist":   3.0,
    "cart_add":   4.0,
    "cart_remove": 1.0,
    "purchase":   5.0,
    "review":     4.5,
}

# Event occurrence probabilities (relative to total traffic)
EVENT_PROBABILITIES = {
    "view":        0.45,
    "click":       0.20,
    "search":      0.15,
    "wishlist":    0.04,
    "cart_add":    0.07,
    "cart_remove": 0.03,
    "purchase":    0.04,
    "review":      0.02,
}

PRODUCT_CATEGORIES = [
    "Electronics",
    "Clothing & Apparel",
    "Books & Education",
    "Home & Garden",
    "Sports & Outdoors",
    "Beauty & Personal Care",
    "Toys & Games",
    "Food & Beverages",
    "Automotive",
    "Health & Wellness",
    "Jewelry & Watches",
    "Office Supplies",
    "Pet Supplies",
    "Music & Instruments",
    "Art & Crafts",
]

CATEGORY_PRICE_RANGES = {
    "Electronics":             (20.0,  2500.0),
    "Clothing & Apparel":      (10.0,   300.0),
    "Books & Education":       (5.0,    150.0),
    "Home & Garden":           (10.0,   800.0),
    "Sports & Outdoors":       (15.0,   600.0),
    "Beauty & Personal Care":  (5.0,    200.0),
    "Toys & Games":            (8.0,    250.0),
    "Food & Beverages":        (3.0,    100.0),
    "Automotive":              (10.0,  1500.0),
    "Health & Wellness":       (5.0,    300.0),
    "Jewelry & Watches":       (20.0,  5000.0),
    "Office Supplies":         (5.0,    400.0),
    "Pet Supplies":            (5.0,    200.0),
    "Music & Instruments":     (15.0,  2000.0),
    "Art & Crafts":            (5.0,    300.0),
}

DEVICES = ["mobile", "desktop", "tablet"]
DEVICE_PROBABILITIES = [0.55, 0.35, 0.10]

PAYMENT_METHODS = ["credit_card", "debit_card", "paypal", "apple_pay", "google_pay", "bank_transfer", "crypto"]
PAYMENT_PROBABILITIES = [0.35, 0.25, 0.20, 0.10, 0.05, 0.03, 0.02]

REGIONS = [
    "North America", "Europe", "Asia Pacific",
    "South America", "Middle East", "Africa", "South Asia"
]
REGION_PROBABILITIES = [0.35, 0.28, 0.20, 0.08, 0.05, 0.02, 0.02]

REFERRERS = [
    "google", "facebook", "instagram", "twitter",
    "email", "direct", "affiliate", "youtube", "tiktok"
]
REFERRER_PROBABILITIES = [0.30, 0.18, 0.12, 0.08, 0.12, 0.10, 0.05, 0.03, 0.02]

# Schema column definitions (used for Parquet/CSV headers)
USER_COLUMNS = [
    "user_id", "username", "email", "age", "gender",
    "location", "country", "region", "signup_date",
    "account_type", "is_premium", "preferred_categories",
    "device_preference", "total_purchases", "total_spend",
    "created_at", "updated_at"
]

PRODUCT_COLUMNS = [
    "product_id", "name", "description", "category",
    "subcategory", "brand", "price", "original_price",
    "discount_pct", "stock_quantity", "rating_avg",
    "rating_count", "is_active", "created_at", "updated_at"
]

TRANSACTION_COLUMNS = [
    "transaction_id", "user_id", "session_id",
    "timestamp", "event_date", "year", "month", "day",
    "product_id", "category", "quantity", "unit_price",
    "total_price", "discount_amount", "final_price",
    "payment_method", "device", "region", "referrer",
    "status"
]

EVENT_COLUMNS = [
    "event_id", "event_type", "user_id", "product_id",
    "session_id", "timestamp", "event_date", "year", "month", "day",
    "device", "region", "referrer", "page_url",
    "search_query", "duration_seconds", "interaction_score"
]

REVIEW_COLUMNS = [
    "review_id", "user_id", "product_id", "transaction_id",
    "rating", "review_text", "sentiment", "helpful_votes",
    "timestamp", "year", "month", "is_verified_purchase"
]
