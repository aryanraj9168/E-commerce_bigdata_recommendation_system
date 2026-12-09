#!/usr/bin/env python3
"""
Self-contained demo data generator.
Runs INSIDE the Spark/PySpark container.
Generates data and writes directly to HDFS and PostgreSQL.

Usage:
    python3 /bigdata/utils/demo_data_generator.py --scale small
    python3 /bigdata/utils/demo_data_generator.py --scale medium
"""

import os, sys, json, random, math, time, logging, argparse
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger('demo_generator')

SCALES = {
    'tiny':   dict(users=2_000,   products=1_000,  events=20_000),
    'small':  dict(users=10_000,  products=5_000,  events=100_000),
    'medium': dict(users=50_000,  products=20_000, events=500_000),
    'large':  dict(users=100_000, products=50_000, events=1_000_000),
}

CATEGORIES = [
    'Electronics','Clothing & Apparel','Books & Education','Home & Garden',
    'Sports & Outdoors','Beauty & Personal Care','Toys & Games','Food & Beverages',
    'Automotive','Health & Wellness','Jewelry & Watches','Office Supplies',
    'Pet Supplies','Music & Instruments','Art & Crafts',
]
CAT_PRICE = {
    'Electronics':(50,2000),'Clothing & Apparel':(15,300),'Books & Education':(8,120),
    'Home & Garden':(20,600),'Sports & Outdoors':(20,500),'Beauty & Personal Care':(10,150),
    'Toys & Games':(10,200),'Food & Beverages':(5,80),'Automotive':(15,1200),
    'Health & Wellness':(10,250),'Jewelry & Watches':(30,3000),'Office Supplies':(8,300),
    'Pet Supplies':(8,180),'Music & Instruments':(20,1500),'Art & Crafts':(8,200),
}
DEVICES    = ['mobile','desktop','tablet']
DEV_W      = [0.55, 0.35, 0.10]
REGIONS    = ['North America','Europe','Asia Pacific','South America','Middle East']
REG_W      = [0.35, 0.28, 0.22, 0.10, 0.05]
REFERRERS  = ['google','facebook','direct','email','instagram','affiliate']
REF_W      = [0.30, 0.18, 0.15, 0.12, 0.12, 0.13]
PAYMENTS   = ['credit_card','debit_card','paypal','apple_pay','google_pay']
PAY_W      = [0.35, 0.25, 0.20, 0.12, 0.08]
EVENT_TYPES= ['view','click','search','wishlist','cart_add','cart_remove','purchase','review']
EVENT_W    = [0.45, 0.20, 0.15, 0.04, 0.07, 0.03, 0.04, 0.02]
EVENT_SCORE= {'view':1.0,'click':2.0,'search':1.5,'wishlist':3.0,'cart_add':4.0,'cart_remove':1.0,'purchase':5.0,'review':4.5}

PRODUCT_NAMES = [
    'Pro Laptop X{}','Wireless Headphones Z{}','Smart Speaker M{}','Gaming Mouse V{}',
    'Mechanical Keyboard {}','4K Monitor {}','Action Camera {}','Smart Watch Series {}',
    'Running Shoes Pro {}','Yoga Mat Premium {}','Coffee Maker {}','Air Purifier {}',
    'Standing Desk {}','Office Chair {}','LED Strip Lights {}','Blender Pro {}',
    'Protein Powder {}','Vitamin Pack {}','Robot Vacuum {}','Portable Charger {}',
]


def weighted_choice(options, weights):
    r = random.random()
    cumulative = 0.0
    for o, w in zip(options, weights):
        cumulative += w
        if r <= cumulative:
            return o
    return options[-1]


def rand_price(category):
    lo, hi = CAT_PRICE.get(category, (10, 200))
    # lognormal-ish
    mu = (lo + hi) / 2
    return round(random.uniform(lo * 0.7, min(hi, mu * 2.5)), 2)


def rand_ts(start_dt, days_range):
    offset_days = random.randint(0, days_range)
    offset_secs = random.randint(0, 86399)
    dt = start_dt + timedelta(days=offset_days, seconds=offset_secs)
    return dt


def zipf_weights(n, alpha=1.6):
    """Power-law weights — top items get disproportionate traffic."""
    raw = [1.0 / (i ** alpha) for i in range(1, n + 1)]
    total = sum(raw)
    return [r / total for r in raw]


def generate(scale='small', seed=42):
    random.seed(seed)
    cfg = SCALES[scale]
    N_USERS    = cfg['users']
    N_PRODUCTS = cfg['products']
    N_EVENTS   = cfg['events']

    START = datetime(2024, 1, 1)
    END   = datetime(2024, 12, 31)
    DAYS  = (END - START).days

    logger.info(f"Generating {scale}: {N_USERS} users, {N_PRODUCTS} products, {N_EVENTS} events")

    # ── USERS ──────────────────────────────────────────────────────
    logger.info("Building users…")
    users = []
    for i in range(1, N_USERS + 1):
        region   = weighted_choice(REGIONS, REG_W)
        country  = {'North America':'United States','Europe':'Germany','Asia Pacific':'Japan',
                     'South America':'Brazil','Middle East':'UAE'}.get(region, 'Unknown')
        age      = random.randint(18, 65)
        acct     = random.choices(['free','basic','premium','enterprise'], [0.65,0.20,0.12,0.03])[0]
        signup   = START - timedelta(days=random.randint(0, 730))
        pref_cats = '|'.join(random.sample(CATEGORIES, random.randint(1, 4)))
        users.append({
            'user_id': f'U{i:07d}',
            'username': f'user_{i}',
            'email': f'user{i}@demo.local',
            'age': age, 'gender': random.choice(['M','F','Other']),
            'location': f'City_{i % 500}', 'country': country, 'region': region,
            'signup_date': signup.strftime('%Y-%m-%d'),
            'account_type': acct,
            'is_premium': 1 if acct in ('premium','enterprise') else 0,
            'preferred_categories': pref_cats,
            'device_preference': weighted_choice(DEVICES, DEV_W),
            'total_purchases': 0, 'total_spend': 0.0,
            'created_at': signup.isoformat(), 'updated_at': datetime.now().isoformat(),
        })

    # ── PRODUCTS ───────────────────────────────────────────────────
    logger.info("Building products…")
    products = []
    cat_weights = [0.18,0.16,0.08,0.09,0.07,0.07,0.06,0.05,0.05,0.05,0.04,0.04,0.03,0.02,0.01]
    for i in range(1, N_PRODUCTS + 1):
        cat   = weighted_choice(CATEGORIES, cat_weights)
        price = rand_price(cat)
        disc  = random.choice([0,0,0,5,10,15,20,25,30]) * 1.0
        orig  = round(price / (1 - disc/100), 2) if disc > 0 else price
        rating_avg = round(random.betavariate(8, 2) * 4 + 1, 1)
        rating_count = max(0, int(random.expovariate(1/50)))
        template = PRODUCT_NAMES[i % len(PRODUCT_NAMES)]
        products.append({
            'product_id': f'P{i:07d}',
            'name': template.format(i % 999 + 1),
            'description': f'High-quality {cat} product model {i}',
            'category': cat,
            'subcategory': cat + ' Accessories',
            'brand': f'Brand_{i % 200 + 1}',
            'price': price, 'original_price': orig, 'discount_pct': disc,
            'stock_quantity': random.choice([0,20,50,100,500,1000]),
            'rating_avg': rating_avg, 'rating_count': rating_count,
            'is_active': 1,
            'created_at': (START - timedelta(days=random.randint(0,365))).isoformat(),
            'updated_at': datetime.now().isoformat(),
        })

    # ── EVENTS ─────────────────────────────────────────────────────
    logger.info(f"Building {N_EVENTS} events (power-law user/product distribution)…")
    user_ids    = [u['user_id'] for u in users]
    product_ids = [p['product_id'] for p in products]
    product_cat = {p['product_id']: p['category'] for p in products}
    product_price = {p['product_id']: p['price'] for p in products}

    # Zipf weights so top 20% of users/products get 80% of traffic
    user_w    = zipf_weights(N_USERS)
    product_w = zipf_weights(N_PRODUCTS)

    events = []
    session_counter = 0
    for i in range(1, N_EVENTS + 1):
        if i % 50000 == 0:
            logger.info(f"  events {i}/{N_EVENTS}")

        # Weighted user + product selection via cumulative lookup
        uid  = user_ids[_weighted_idx(user_w)]
        pid  = product_ids[_weighted_idx(product_w)]
        etype = weighted_choice(EVENT_TYPES, EVENT_W)
        ts   = rand_ts(START, DAYS)
        dev  = weighted_choice(DEVICES, DEV_W)
        reg  = weighted_choice(REGIONS, REG_W)
        ref  = weighted_choice(REFERRERS, REF_W)
        session_counter += random.randint(0, 2)
        sid  = f'S{(session_counter // 3) + 1:09d}'

        ev = {
            'event_id': f'E{i:011d}',
            'event_type': etype, 'user_id': uid, 'product_id': pid,
            'session_id': sid, 'timestamp': ts.isoformat(),
            'event_date': ts.strftime('%Y-%m-%d'),
            'year': ts.year, 'month': ts.month, 'day': ts.day, 'hour': ts.hour,
            'device': dev, 'region': reg, 'referrer': ref,
            'page_url': f'/product/{pid}',
            'search_query': None, 'duration_seconds': random.randint(1, 300),
            'interaction_score': EVENT_SCORE.get(etype, 1.0),
            'category': product_cat.get(pid, 'Unknown'),
        }
        if etype == 'search':
            ev['search_query'] = random.choice(['wireless headphones','laptop','smart watch','shoes','coffee maker'])
        events.append(ev)

    # ── TRANSACTIONS (purchase events → transactions) ───────────────
    logger.info("Building transactions from purchase events…")
    transactions = []
    user_spend = {}
    user_purchase_count = {}
    t_idx = 0
    for ev in events:
        if ev['event_type'] != 'purchase':
            continue
        t_idx += 1
        pid   = ev['product_id']
        uid   = ev['user_id']
        qty   = random.choices([1,2,3,4,5],[0.55,0.20,0.12,0.08,0.05])[0]
        uprice = product_price.get(pid, 50.0)
        total  = round(uprice * qty, 2)
        disc   = round(total * random.choice([0,0,0,0.05,0.10,0.15,0.20]), 2)
        final  = round(max(total - disc, 0.01), 2)
        status = random.choices(['completed','refunded','failed'], [0.92,0.05,0.03])[0]

        ts = datetime.fromisoformat(ev['timestamp'])
        transactions.append({
            'transaction_id': f'T{t_idx:010d}',
            'user_id': uid, 'session_id': ev['session_id'],
            'timestamp': ev['timestamp'], 'event_date': ev['event_date'],
            'year': ev['year'], 'month': ev['month'], 'day': ev['day'], 'hour': ev['hour'],
            'product_id': pid, 'category': ev['category'],
            'quantity': qty, 'unit_price': uprice, 'total_price': total,
            'discount_amount': disc, 'final_price': final,
            'payment_method': weighted_choice(PAYMENTS, PAY_W),
            'device': ev['device'], 'region': ev['region'], 'referrer': ev['referrer'],
            'status': status,
        })
        if status == 'completed':
            user_spend[uid]           = user_spend.get(uid, 0) + final
            user_purchase_count[uid]  = user_purchase_count.get(uid, 0) + 1

    # update user spend / purchase count
    for u in users:
        uid = u['user_id']
        u['total_purchases'] = user_purchase_count.get(uid, 0)
        u['total_spend']     = round(user_spend.get(uid, 0.0), 2)

    # ── REVIEWS ────────────────────────────────────────────────────
    logger.info("Building reviews…")
    completed_txns = [t for t in transactions if t['status'] == 'completed']
    sample_size    = min(len(completed_txns), max(1, int(len(completed_txns) * 0.15)))
    review_txns    = random.sample(completed_txns, sample_size)

    reviews = []
    for i, txn in enumerate(review_txns, 1):
        rating = random.choices([1,2,3,4,5],[0.05,0.08,0.12,0.30,0.45])[0]
        ts = datetime.fromisoformat(txn['timestamp']) + timedelta(days=random.randint(1,30))
        reviews.append({
            'review_id': f'R{i:010d}',
            'user_id': txn['user_id'], 'product_id': txn['product_id'],
            'transaction_id': txn['transaction_id'],
            'rating': rating,
            'review_text': ['Great product!','Very satisfied','Decent quality','Not bad','Excellent value'][rating-1],
            'sentiment': 'positive' if rating>=4 else ('neutral' if rating==3 else 'negative'),
            'helpful_votes': random.randint(0, 50),
            'timestamp': ts.isoformat(),
            'year': ts.year, 'month': ts.month,
            'is_verified_purchase': 1,
        })

    logger.info(f"Generated: {len(users)} users, {len(products)} products, "
                f"{len(events)} events, {len(transactions)} transactions, {len(reviews)} reviews")

    return {
        'users': users, 'products': products,
        'events': events, 'transactions': transactions,
        'reviews': reviews,
    }


def _weighted_idx(weights):
    """Fast weighted random index selection."""
    r = random.random()
    cumulative = 0.0
    for i, w in enumerate(weights):
        cumulative += w
        if r <= cumulative:
            return i
    return len(weights) - 1


def save_csv(data, output_dir='/data/raw'):
    """Save all datasets as CSV files to output_dir."""
    import csv
    os.makedirs(output_dir, exist_ok=True)

    for name, rows in data.items():
        if not rows:
            continue
        out_dir = os.path.join(output_dir, name)
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, f'{name}.csv')
        with open(path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        size_mb = os.path.getsize(path) / 1024 / 1024
        logger.info(f"  Saved {name}.csv  {len(rows):,} rows  {size_mb:.1f} MB")


def upload_to_hdfs(output_dir='/data/raw', hdfs_raw='/ecommerce/raw'):
    """Upload CSV files from local to HDFS."""
    import subprocess
    entities = ['users','products','events','transactions','reviews']
    for entity in entities:
        local_path = os.path.join(output_dir, entity, f'{entity}.csv')
        if not os.path.exists(local_path):
            logger.warning(f"  Skip HDFS upload for {entity} — file not found")
            continue
        hdfs_dir  = f'{hdfs_raw}/{entity}'
        hdfs_dest = f'{hdfs_dir}/{entity}.csv'
        # mkdir + put
        subprocess.run(['hdfs','dfs','-mkdir','-p', hdfs_dir], capture_output=True)
        subprocess.run(['hdfs','dfs','-rm','-f', hdfs_dest], capture_output=True)
        result = subprocess.run(['hdfs','dfs','-put', local_path, hdfs_dest], capture_output=True, text=True)
        if result.returncode == 0:
            logger.info(f"  HDFS: uploaded {entity} → {hdfs_dest}")
        else:
            logger.error(f"  HDFS upload failed for {entity}: {result.stderr}")


def populate_postgres_direct(data, pg_url):
    """
    Write products and users directly to PostgreSQL using psycopg2.
    This populates the serving layer independently of Spark.
    """
    import psycopg2
    # Parse jdbc URL → psycopg2 DSN
    # pg_url like postgresql://user:pass@host:port/db
    conn = psycopg2.connect(pg_url)
    cur  = conn.cursor()

    # ── Products ────────────────────────────────
    logger.info(f"  Inserting {len(data['products']):,} products into PostgreSQL…")
    cur.execute("TRUNCATE TABLE products CASCADE;")
    for p in data['products']:
        cur.execute("""
            INSERT INTO products(product_id,name,description,category,subcategory,brand,
                price,original_price,discount_pct,stock_quantity,rating_avg,rating_count,is_active,created_at,updated_at)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT(product_id) DO NOTHING
        """, (
            p['product_id'], p['name'], p['description'], p['category'], p['subcategory'], p['brand'],
            p['price'], p['original_price'], p['discount_pct'], p['stock_quantity'],
            p['rating_avg'], p['rating_count'], bool(p['is_active']),
            p['created_at'], p['updated_at'],
        ))

    # ── Users (e-commerce, not application users) ────────────────────
    # We insert into a separate concept — just update total_purchases/spend on existing app users
    # and also add e-commerce users (they won't have passwords = not application users)
    logger.info(f"  Inserting e-commerce customers into PostgreSQL users table…")
    batch_size = 500
    users_to_insert = data['users'][:min(len(data['users']), 5000)]  # limit for serving layer demo
    for i in range(0, len(users_to_insert), batch_size):
        batch = users_to_insert[i:i+batch_size]
        for u in batch:
            cur.execute("""
                INSERT INTO users(user_id,username,email,hashed_password,role,age,gender,
                    location,country,region,account_type,is_premium,preferred_categories,
                    device_preference,total_purchases,total_spend,is_active,created_at,updated_at)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT(user_id) DO UPDATE SET
                    total_purchases=EXCLUDED.total_purchases,
                    total_spend=EXCLUDED.total_spend,
                    updated_at=EXCLUDED.updated_at
            """, (
                u['user_id'], u['username'], u['email'],
                '$2b$12$DEMO_HASH_NOT_FOR_LOGIN', 'user',
                u['age'], u['gender'], u['location'], u['country'], u['region'],
                u['account_type'], bool(u['is_premium']), u['preferred_categories'],
                u['device_preference'], u['total_purchases'], u['total_spend'],
                True, u['created_at'], u['updated_at'],
            ))

    conn.commit()
    cur.close()
    conn.close()
    logger.info("  PostgreSQL direct insert complete.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--scale',  default='small', choices=list(SCALES.keys()))
    parser.add_argument('--seed',   type=int, default=42)
    parser.add_argument('--output', default='/data/raw')
    parser.add_argument('--hdfs',   default='/ecommerce/raw')
    parser.add_argument('--pg-url', default=os.getenv('POSTGRES_URL_SYNC',
        'postgresql://bigdata:bigdata_secure_password@postgres:5432/ecommerce_bigdata'))
    parser.add_argument('--skip-hdfs',   action='store_true')
    parser.add_argument('--skip-pg',     action='store_true')
    args = parser.parse_args()

    t0 = time.time()
    data = generate(scale=args.scale, seed=args.seed)

    logger.info("Saving CSV files locally…")
    save_csv(data, args.output)

    if not args.skip_hdfs:
        logger.info("Uploading to HDFS…")
        upload_to_hdfs(args.output, args.hdfs)

    if not args.skip_pg:
        logger.info("Inserting into PostgreSQL…")
        try:
            populate_postgres_direct(data, args.pg_url)
        except Exception as e:
            logger.error(f"PostgreSQL insert failed: {e}")

    elapsed = time.time() - t0
    logger.info(f"Done in {elapsed:.1f}s")
    print(json.dumps({
        'users': len(data['users']),
        'products': len(data['products']),
        'events': len(data['events']),
        'transactions': len(data['transactions']),
        'reviews': len(data['reviews']),
        'elapsed_s': round(elapsed, 1),
    }))
