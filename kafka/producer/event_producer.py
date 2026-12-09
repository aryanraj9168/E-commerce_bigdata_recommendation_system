#!/usr/bin/env python3
"""
Kafka Event Producer
=====================
Simulates a live e-commerce event stream by generating realistic
events and publishing them to Kafka topics at a configurable rate.

Topics:
  ecommerce-events  → all event types (primary stream)
  purchase-events   → purchase subset (higher retention)
  click-events      → click/view subset
  search-events     → search events

Run:
  python event_producer.py --events-per-second 100
"""

import os
import sys
import json
import time
import random
import signal
import logging
import argparse
from datetime import datetime
from typing import Optional

from kafka import KafkaProducer
from kafka.errors import KafkaError

# Add path to import schema
sys.path.insert(0, "/app")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("event_producer")

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
EVENTS_PER_SEC  = int(os.getenv("EVENTS_PER_SECOND", "100"))
RUNNING         = True

CATEGORIES = [
    "Electronics", "Clothing & Apparel", "Books & Education", "Home & Garden",
    "Sports & Outdoors", "Beauty & Personal Care", "Toys & Games", "Food & Beverages",
    "Automotive", "Health & Wellness", "Jewelry & Watches", "Office Supplies",
    "Pet Supplies", "Music & Instruments", "Art & Crafts",
]

EVENT_TYPES      = ["view", "click", "search", "wishlist", "cart_add", "cart_remove", "purchase", "review"]
EVENT_PROBS      = [0.45,    0.20,    0.15,     0.04,        0.07,       0.03,         0.04,       0.02]
DEVICES          = ["mobile", "desktop", "tablet"]
DEVICE_PROBS     = [0.55, 0.35, 0.10]
REGIONS          = ["North America", "Europe", "Asia Pacific", "South America", "Middle East"]
REGION_PROBS     = [0.35, 0.28, 0.22, 0.10, 0.05]

PRODUCT_NAMES = [
    "Premium Laptop X1", "Smart Headphones Pro", "Wireless Speaker Ultra",
    "Running Shoes Elite", "Coffee Maker Deluxe", "Yoga Mat Premium",
    "Gaming Mouse X500", "Mechanical Keyboard Z1", "Smart Watch Series 5",
    "Protein Powder Premium", "Air Purifier Max", "Robot Vacuum Pro",
    "Portable Charger 20K", "Noise Cancelling Buds", "4K Monitor 27in",
    "Office Chair Ergonomic", "Standing Desk Pro", "LED Strip Lights",
    "Blender High-Speed", "Electric Toothbrush V2",
]

SEARCH_TERMS = [
    "wireless headphones", "laptop under 1000", "gaming keyboard",
    "running shoes", "smart watch", "coffee maker", "yoga mat",
    "protein powder", "air purifier", "robot vacuum",
    "portable charger", "4k monitor", "office chair",
    "led lights", "blender", "electric toothbrush",
]


def signal_handler(sig, frame):
    global RUNNING
    logger.info("Received shutdown signal. Stopping producer...")
    RUNNING = False


def create_producer(retries: int = 10) -> Optional[KafkaProducer]:
    """Create Kafka producer with retry logic."""
    for attempt in range(retries):
        try:
            producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
                acks="all",
                retries=3,
                linger_ms=10,          # small batching
                batch_size=16384,
                compression_type="gzip",
                max_block_ms=10000,
            )
            logger.info(f"Connected to Kafka at {KAFKA_BOOTSTRAP}")
            return producer
        except Exception as e:
            logger.warning(f"Kafka connection attempt {attempt+1}/{retries} failed: {e}")
            time.sleep(5)
    return None


def generate_event() -> dict:
    """Generate a single realistic e-commerce event."""
    event_type = random.choices(EVENT_TYPES, weights=EVENT_PROBS, k=1)[0]
    user_id    = f"U{random.randint(1, 100000):07d}"
    product_id = f"P{random.randint(1, 50000):07d}"
    session_id = f"S{random.randint(1, 200000):09d}"
    category   = random.choice(CATEGORIES)
    device     = random.choices(DEVICES, weights=DEVICE_PROBS, k=1)[0]
    region     = random.choices(REGIONS, weights=REGION_PROBS, k=1)[0]
    now        = datetime.utcnow()

    event = {
        "event_id":          f"E{random.randint(1, 10**11):011d}",
        "event_type":        event_type,
        "user_id":           user_id,
        "product_id":        product_id,
        "product_name":      random.choice(PRODUCT_NAMES),
        "session_id":        session_id,
        "timestamp":         now.isoformat(),
        "timestamp_ms":      int(now.timestamp() * 1000),
        "device":            device,
        "region":            region,
        "category":          category,
        "referrer":          random.choice(["google", "facebook", "direct", "email", "instagram"]),
        "interaction_score": {
            "view": 1.0, "click": 2.0, "search": 1.5,
            "wishlist": 3.0, "cart_add": 4.0, "cart_remove": 1.0,
            "purchase": 5.0, "review": 4.5,
        }.get(event_type, 1.0),
    }

    # Add type-specific fields
    if event_type == "purchase":
        price = round(random.lognormal(4.0, 0.8), 2)
        event.update({
            "price":          max(1.0, min(price, 5000.0)),
            "quantity":       random.choices([1, 2, 3], weights=[0.7, 0.2, 0.1])[0],
            "payment_method": random.choice(["credit_card", "paypal", "debit_card", "apple_pay"]),
            "revenue":        round(price * event.get("quantity", 1), 2),
        })
    elif event_type == "search":
        event["search_query"] = random.choice(SEARCH_TERMS)
    elif event_type == "review":
        event["rating"] = random.choices([1, 2, 3, 4, 5], weights=[0.05, 0.08, 0.12, 0.30, 0.45])[0]
    elif event_type in ("cart_add", "cart_remove"):
        event["price"] = round(random.lognormal(4.0, 0.8), 2)

    return event


def route_event(event: dict) -> list:
    """Route an event to the appropriate topic(s)."""
    routes = [("ecommerce-events", event["user_id"])]  # always goes to primary topic

    if event["event_type"] == "purchase":
        routes.append(("purchase-events", event["user_id"]))
    elif event["event_type"] in ("click", "view"):
        routes.append(("click-events", event["session_id"]))
    elif event["event_type"] == "search":
        routes.append(("search-events", event["user_id"]))

    return routes


def main():
    signal.signal(signal.SIGINT,  signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    parser = argparse.ArgumentParser()
    parser.add_argument("--events-per-second", type=int, default=EVENTS_PER_SEC)
    parser.add_argument("--max-events", type=int, default=0, help="0 = unlimited")
    args = parser.parse_args()

    eps          = args.events_per_second
    max_events   = args.max_events
    sleep_per_ev = 1.0 / eps if eps > 0 else 0

    producer = create_producer()
    if not producer:
        logger.error("Failed to connect to Kafka. Exiting.")
        sys.exit(1)

    total_sent  = 0
    errors      = 0
    batch_start = time.time()
    last_log    = time.time()

    logger.info(f"Starting event stream at {eps} events/sec...")

    try:
        while RUNNING:
            if max_events > 0 and total_sent >= max_events:
                logger.info(f"Reached max events ({max_events}). Stopping.")
                break

            event = generate_event()
            routes = route_event(event)

            for topic, key in routes:
                try:
                    producer.send(topic, key=key, value=event)
                    total_sent += 1
                except KafkaError as e:
                    errors += 1
                    logger.warning(f"Send error ({topic}): {e}")

            # Throttle to target rate
            if sleep_per_ev > 0:
                time.sleep(sleep_per_ev)

            # Periodic logging every 10 seconds
            now = time.time()
            if now - last_log >= 10:
                elapsed = now - batch_start
                actual_eps = total_sent / elapsed if elapsed > 0 else 0
                logger.info(
                    f"  Events: {total_sent:,} | "
                    f"Rate: {actual_eps:.1f}/s | "
                    f"Errors: {errors}"
                )
                last_log = now

    except Exception as e:
        logger.error(f"Producer error: {e}")
    finally:
        producer.flush()
        producer.close()
        elapsed = time.time() - batch_start
        logger.info(f"Producer stopped. Sent {total_sent:,} events in {elapsed:.1f}s. Errors: {errors}")


if __name__ == "__main__":
    main()
