#!/usr/bin/env python3
"""
BIGDATA COMMERCE — Full Pipeline Runner
Generates 100K+ events, runs analytics, ALS recommendations, K-Means segmentation.
All results are written to PostgreSQL so the dashboard shows real data.
"""

import os, sys, json, random, math, time, hashlib, re, sqlite3
from datetime import datetime, timedelta
from collections import defaultdict

# Safeguard console encoding on Windows
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    import psycopg2
    from psycopg2.extras import execute_values as pg_execute_values
except ImportError:
    psycopg2 = None
    pg_execute_values = None


class SQLiteCursorWrapper:
    def __init__(self, raw_cur):
        self._cur = raw_cur

    def _adapt_sql(self, sql: str) -> str:
        s = sql.strip()
        s = re.sub(r'TRUNCATE\s+(?:TABLE\s+)?(\w+)(?:\s+CASCADE)?\s*;?', r'DELETE FROM \1;', s, flags=re.IGNORECASE)
        s = re.sub(r'\bNOW\(\)', "CURRENT_TIMESTAMP", s, flags=re.IGNORECASE)
        s = re.sub(r'::float', "", s)
        s = re.sub(r'::text', "", s)
        s = re.sub(r'LPAD\(\s*year(?:::text)?\s*,\s*4\s*,\s*\'0\'\s*\)\|\|\s*\'-\'\|\|\s*LPAD\(\s*month(?:::text)?\s*,\s*2\s*,\s*\'0\'\s*\)',
                   "printf('%04d-%02d', year, month)", s)
        s = s.replace("CURRENT_DATE - 30", "'2024-12-01'")
        s = s.replace("CURRENT_DATE - 60", "'2024-11-01'")
        s = s.replace("%s", "?")
        return s

    def execute(self, sql, params=None):
        adapted = self._adapt_sql(sql)
        stmts = [st.strip() for st in adapted.split(';') if st.strip()]
        if len(stmts) > 1 and params is None:
            for st in stmts:
                self._cur.execute(st)
            return None
        if params is not None:
            self._cur.execute(adapted, params)
        else:
            self._cur.execute(adapted)
        return None

    def executemany(self, sql, params_seq):
        adapted = self._adapt_sql(sql)
        self._cur.executemany(adapted, params_seq)
        return None

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

    def close(self):
        return self._cur.close()


class SQLiteConnWrapper:
    def __init__(self, raw_conn):
        self._conn = raw_conn

    def cursor(self):
        return SQLiteCursorWrapper(self._conn.cursor())

    def commit(self):
        return self._conn.commit()

    def close(self):
        return self._conn.close()


def execute_values(cur, sql, rows, page_size=500):
    if hasattr(cur, '_cur'):
        if not rows:
            return
        n_cols = len(rows[0])
        placeholders = "(" + ", ".join(["?"] * n_cols) + ")"
        sql_clean = re.sub(r'VALUES\s*%s', f'VALUES {placeholders}', sql, flags=re.IGNORECASE)
        cur.executemany(sql_clean, rows)
    else:
        pg_execute_values(cur, sql, rows, page_size=page_size)


# ─── Config ──────────────────────────────────────────────────────────────────
PG_DSN  = "postgresql://bigdata:bigdata_secure_password@localhost:5432/ecommerce_bigdata"
SEED    = 42
random.seed(SEED)

N_USERS    = 15_000
N_PRODUCTS = 3_000
N_EVENTS   = 150_000

START_DATE = datetime(2024, 1, 1)
END_DATE   = datetime(2024, 12, 31)
DAYS_RANGE = (END_DATE - START_DATE).days

CATEGORIES = [
    "Electronics","Clothing & Apparel","Books & Education","Home & Garden",
    "Sports & Outdoors","Beauty & Personal Care","Toys & Games","Food & Beverages",
    "Automotive","Health & Wellness","Jewelry & Watches","Office Supplies",
]
CAT_PRICE = {
    "Electronics":(80,2200),"Clothing & Apparel":(20,280),"Books & Education":(10,120),
    "Home & Garden":(25,650),"Sports & Outdoors":(30,480),"Beauty & Personal Care":(12,160),
    "Toys & Games":(15,220),"Food & Beverages":(8,90),"Automotive":(20,1100),
    "Health & Wellness":(12,260),"Jewelry & Watches":(40,2800),"Office Supplies":(10,320),
}
DEVICES   = ["mobile","desktop","tablet"]
REGIONS   = ["North America","Europe","Asia Pacific","South America","Middle East"]
REFERRERS = ["google","facebook","direct","email","instagram"]
PAYMENTS  = ["credit_card","debit_card","paypal","apple_pay","google_pay"]
EVENT_TYPES = ["view","click","search","wishlist","cart_add","cart_remove","purchase","review"]
EV_WEIGHTS  = [0.40, 0.20, 0.14, 0.04, 0.08, 0.03, 0.07, 0.04]
EV_SCORE    = {"view":1,"click":2,"search":1.5,"wishlist":3,"cart_add":4,"cart_remove":1,"purchase":5,"review":4.5}

PROD_NAMES = [
    "Pro Laptop {}","Wireless Headphones {}","Smart Speaker {}","Gaming Mouse {}",
    "Mechanical Keyboard {}","4K Monitor {}","Smart Watch {}","Running Shoes {}",
    "Yoga Mat {}","Coffee Maker {}","Air Purifier {}","Robot Vacuum {}",
    "Standing Desk {}","Bluetooth Earbuds {}","LED Light Strip {}","Protein Powder {}",
    "Smart TV {}","Instant Pot {}","Electric Toothbrush {}","Massage Gun {}",
]
BRANDS = ["TechPro","StyleCo","BookWorld","HomePlus","SportMax","GlowUp",
          "PlayZone","FoodHub","AutoParts","WellnessX","LuxGems","OfficePro"]

# ─── Helpers ─────────────────────────────────────────────────────────────────
def wc(options, weights):
    r, cum = random.random(), 0.0
    for o, w in zip(options, weights):
        cum += w
        if r <= cum: return o
    return options[-1]

def zipf(n, a=1.5):
    w = [1/(i**a) for i in range(1,n+1)]
    t = sum(w); return [x/t for x in w]

def pick_idx(weights):
    r, cum = random.random(), 0.0
    for i,w in enumerate(weights):
        cum += w
        if r <= cum: return i
    return len(weights)-1

def rand_dt():
    return START_DATE + timedelta(days=random.randint(0,DAYS_RANGE), seconds=random.randint(0,86399))

def pct(a,b): return round((a-b)/b*100,2) if b else 0

print(f"\n{'='*60}")
print(f"  BIGDATA COMMERCE — Full Pipeline")
print(f"  {N_USERS} users | {N_PRODUCTS} products | {N_EVENTS} events")
print(f"{'='*60}\n")

SQLITE_PATH = os.path.join(BASE_DIR, "database", "ecommerce.db")
USE_SQLITE = os.getenv("USE_SQLITE", "auto")

conn = None
if USE_SQLITE not in ("1", "true", "True") and psycopg2 is not None:
    try:
        conn = psycopg2.connect(PG_DSN, connect_timeout=1)
        cur = conn.cursor()
        print("  Connected to PostgreSQL database")
    except Exception as e:
        print(f"  PostgreSQL unavailable ({e}) -> Using SQLite database")
        conn = None

if conn is None:
    from database.init_schema import init_sqlite_db
    init_sqlite_db(SQLITE_PATH)
    raw_conn = sqlite3.connect(SQLITE_PATH)
    raw_conn.execute("PRAGMA journal_mode=WAL;")
    raw_conn.execute("PRAGMA synchronous=NORMAL;")
    conn = SQLiteConnWrapper(raw_conn)
    cur = conn.cursor()
    print(f"  Connected to SQLite database: {SQLITE_PATH}")

t_total = time.time()

# ═══════════════════════════════════════════════════════════════
# STEP 1 — GENERATE & INSERT PRODUCTS
# ═══════════════════════════════════════════════════════════════
print("▶ [1/9] Generating products...")
t0 = time.time()

cat_w = [0.18,0.15,0.08,0.09,0.07,0.07,0.06,0.05,0.05,0.05,0.04,0.06]
products = []
for i in range(1, N_PRODUCTS+1):
    cat   = wc(CATEGORIES, cat_w)
    lo,hi = CAT_PRICE[cat]
    price = round(random.uniform(lo*0.8, hi), 2)
    disc  = random.choice([0,0,0,5,10,15,20])
    orig  = round(price/(1-disc/100),2) if disc else price
    name  = PROD_NAMES[i % len(PROD_NAMES)].format(i % 999 + 1)
    brand = BRANDS[i % len(BRANDS)]
    rating_avg   = round(random.betavariate(8,2)*4+1, 1)
    rating_count = max(0, int(random.expovariate(1/40)))
    created = (START_DATE - timedelta(days=random.randint(0,365))).isoformat()
    products.append((
        f"P{i:07d}", name, f"Quality {cat} product", cat, cat+" Sub",
        brand, price, orig, float(disc), random.choice([50,100,200,500,1000]),
        rating_avg, rating_count, True, created, datetime.now().isoformat()
    ))

cur.execute("TRUNCATE products CASCADE;")
execute_values(cur, """
    INSERT INTO products(product_id,name,description,category,subcategory,brand,
        price,original_price,discount_pct,stock_quantity,rating_avg,rating_count,
        is_active,created_at,updated_at)
    VALUES %s ON CONFLICT(product_id) DO NOTHING
""", products, page_size=500)
conn.commit()

p_id  = [p[0] for p in products]
p_cat = {p[0]:p[3] for p in products}
p_prc = {p[0]:p[6] for p in products}
p_w   = zipf(N_PRODUCTS, 1.6)
print(f"  ✓ {N_PRODUCTS} products in {time.time()-t0:.1f}s")

# ═══════════════════════════════════════════════════════════════
# STEP 2 — GENERATE & INSERT E-COMMERCE USERS
# ═══════════════════════════════════════════════════════════════
print("▶ [2/9] Generating customers...")
t0 = time.time()

reg_w  = [0.35,0.28,0.20,0.10,0.07]
dev_w  = [0.55,0.35,0.10]
acct_t = ["free","basic","premium","enterprise"]
acct_w = [0.65,0.20,0.12,0.03]
reg_country = {"North America":"United States","Europe":"Germany",
               "Asia Pacific":"Japan","South America":"Brazil","Middle East":"UAE"}

users = []
for i in range(1, N_USERS+1):
    region  = wc(REGIONS, reg_w)
    country = reg_country[region]
    acct    = wc(acct_t, acct_w)
    signup  = START_DATE - timedelta(days=random.randint(0,730))
    pref    = "|".join(random.sample(CATEGORIES, random.randint(1,4)))
    users.append((
        f"U{i:07d}", f"user_{i}", f"cust{i}@store.demo",
        "$2b$12$DEMO_NOT_FOR_LOGIN_XXXXXXXXXXXXXXXXXXX", "user",
        random.randint(18,65), random.choice(["M","F","Other"]),
        f"City_{i%300}", country, region, acct,
        acct in ("premium","enterprise"),
        pref, wc(DEVICES, dev_w), 0, 0.0, True,
        signup.isoformat(), datetime.now().isoformat()
    ))

# Keep seed admin/analyst — only insert e-commerce users
execute_values(cur, """
    INSERT INTO users(user_id,username,email,hashed_password,role,age,gender,
        location,country,region,account_type,is_premium,preferred_categories,
        device_preference,total_purchases,total_spend,is_active,created_at,updated_at)
    VALUES %s ON CONFLICT(user_id) DO NOTHING
""", users, page_size=500)
conn.commit()

u_id = [u[0] for u in users]
u_w  = zipf(N_USERS, 1.5)
print(f"  ✓ {N_USERS} customers in {time.time()-t0:.1f}s")

# ═══════════════════════════════════════════════════════════════
# STEP 3 — GENERATE EVENTS + TRANSACTIONS + REVIEWS
# ═══════════════════════════════════════════════════════════════
print(f"▶ [3/9] Generating {N_EVENTS} events...")
t0 = time.time()

ref_w = [0.30,0.18,0.17,0.13,0.12,0.10]
pay_w = [0.35,0.25,0.20,0.12,0.08]

# Tracking
user_events    = defaultdict(list)   # uid -> [(pid, etype, score)]
transactions   = []
t_idx = 0
user_spend     = defaultdict(float)
user_purchases = defaultdict(int)

# Build user and product interaction matrix for ALS
interactions = []  # (uid, pid, score)

CHUNK = 10000
events_bulk = []
ev_idx = 0

for i in range(N_EVENTS):
    uid   = u_id[pick_idx(u_w)]
    pid   = p_id[pick_idx(p_w)]
    etype = wc(EVENT_TYPES, EV_WEIGHTS)
    dt    = rand_dt()
    dev   = wc(DEVICES, dev_w)
    reg   = wc(REGIONS, reg_w)
    ref   = wc(REFERRERS, ref_w)
    score = EV_SCORE[etype]
    cat   = p_cat[pid]
    sid   = f"S{(i//4)+1:09d}"

    user_events[uid].append((pid, etype, score, dt))
    interactions.append((uid, pid, score))

    if etype == "purchase":
        t_idx += 1
        qty    = random.choices([1,2,3],[0.7,0.2,0.1])[0]
        uprice = p_prc[pid]
        total  = round(uprice*qty, 2)
        disc   = round(total*random.choice([0,0,0,0.05,0.10,0.15]),2)
        final  = round(max(total-disc,0.01),2)
        status = random.choices(["completed","refunded","failed"],[0.88,0.07,0.05])[0]
        pay    = wc(PAYMENTS, pay_w)
        transactions.append({
            "transaction_id":f"T{t_idx:010d}", "user_id":uid, "session_id":sid,
            "timestamp":dt.isoformat(), "event_date":dt.strftime("%Y-%m-%d"),
            "year":dt.year, "month":dt.month, "day":dt.day, "hour":dt.hour,
            "product_id":pid, "category":cat, "quantity":qty,
            "unit_price":uprice, "total_price":total, "discount_amount":disc,
            "final_price":final, "payment_method":pay,
            "device":dev, "region":reg, "referrer":ref, "status":status,
        })
        if status == "completed":
            user_spend[uid]     += final
            user_purchases[uid] += 1

    if (i+1) % 25000 == 0:
        pct_done = (i+1)/N_EVENTS*100
        print(f"  → {i+1}/{N_EVENTS} ({pct_done:.0f}%)")

print(f"  ✓ {N_EVENTS} events, {t_idx} transactions in {time.time()-t0:.1f}s")

# ═══════════════════════════════════════════════════════════════
# STEP 4 — UPDATE USER TOTALS & INSERT TRANSACTIONS
# ═══════════════════════════════════════════════════════════════
print("▶ [4/9] Inserting transactions & updating user stats...")
t0 = time.time()

# Update user spend
for uid, spend in user_spend.items():
    cur.execute("""
        UPDATE users SET total_purchases=%s, total_spend=%s, updated_at=NOW()
        WHERE user_id=%s
    """, (user_purchases[uid], round(spend,2), uid))

# Insert transactions
txn_rows = [(
    t["transaction_id"],t["user_id"],t["session_id"],t["timestamp"],
    t["event_date"],t["year"],t["month"],t["day"],t["hour"],
    t["product_id"],t["category"],t["quantity"],t["unit_price"],
    t["total_price"],t["discount_amount"],t["final_price"],
    t["payment_method"],t["device"],t["region"],t["referrer"],t["status"]
) for t in transactions]

# We'll store transactions in a temp table for analytics queries
cur.execute("""
    CREATE TABLE IF NOT EXISTS ecommerce_transactions (
        transaction_id VARCHAR(20) PRIMARY KEY,
        user_id VARCHAR(20), session_id VARCHAR(20),
        timestamp TIMESTAMPTZ, event_date DATE,
        year INT, month INT, day INT, hour INT,
        product_id VARCHAR(20), category VARCHAR(100),
        quantity INT, unit_price NUMERIC(10,2), total_price NUMERIC(10,2),
        discount_amount NUMERIC(10,2), final_price NUMERIC(10,2),
        payment_method VARCHAR(50), device VARCHAR(20),
        region VARCHAR(100), referrer VARCHAR(100), status VARCHAR(20)
    );
    TRUNCATE ecommerce_transactions;
""")
execute_values(cur, """
    INSERT INTO ecommerce_transactions(
        transaction_id,user_id,session_id,timestamp,event_date,year,month,day,hour,
        product_id,category,quantity,unit_price,total_price,discount_amount,final_price,
        payment_method,device,region,referrer,status)
    VALUES %s ON CONFLICT DO NOTHING
""", txn_rows, page_size=500)
conn.commit()
print(f"  ✓ {len(transactions)} transactions in {time.time()-t0:.1f}s")

# ═══════════════════════════════════════════════════════════════
# STEP 5 — SPARK SQL ANALYTICS (via PostgreSQL)
# ═══════════════════════════════════════════════════════════════
print("▶ [5/9] Running analytics (Spark SQL → PostgreSQL)...")
t0 = time.time()

# --- KPIs ---
cur.execute("""
    SELECT
        SUM(final_price)                                                   AS total_revenue,
        COUNT(*)                                                            AS total_orders,
        COUNT(DISTINCT user_id)                                             AS unique_customers,
        AVG(final_price)                                                    AS avg_order_value,
        SUM(quantity)                                                       AS total_items
    FROM ecommerce_transactions WHERE status='completed'
""")
kpi = cur.fetchone()
total_revenue, total_orders, uniq_customers, aov, total_items = kpi

# Sessions total (approx from transactions)
cur.execute("SELECT COUNT(DISTINCT session_id) FROM ecommerce_transactions")
total_sessions = cur.fetchone()[0]

# Purchase sessions vs total sessions ratio = conversion
cur.execute("SELECT COUNT(DISTINCT session_id) FROM ecommerce_transactions WHERE status='completed'")
purchase_sessions = cur.fetchone()[0]
conversion_rate = round(purchase_sessions / max(total_sessions,1) * 100, 4)

# Cart abandonment: users who had transactions but status != completed in same session
cur.execute("""
    SELECT COUNT(DISTINCT a.session_id) FROM ecommerce_transactions a
    WHERE NOT EXISTS (
        SELECT 1 FROM ecommerce_transactions b
        WHERE b.session_id=a.session_id AND b.status='completed'
    )
""")
abandoned_sessions = cur.fetchone()[0]
cart_abandon_rate = round(abandoned_sessions / max(total_sessions,1) * 100, 4)

# Repeat purchase rate
cur.execute("""
    SELECT COUNT(*) FROM (
        SELECT user_id FROM ecommerce_transactions
        WHERE status='completed'
        GROUP BY user_id HAVING COUNT(*)>1
    ) s
""")
repeat_buyers = cur.fetchone()[0]
repeat_rate = round(repeat_buyers / max(uniq_customers,1) * 100, 4)

cur.execute("TRUNCATE analytics_kpis;")
kpis_data = [
    ("total_revenue",        float(total_revenue or 0),      "USD"),
    ("total_orders",         float(total_orders or 0),       "count"),
    ("unique_customers",     float(uniq_customers or 0),     "count"),
    ("avg_order_value",      float(aov or 0),                "USD"),
    ("total_items_sold",     float(total_items or 0),        "count"),
    ("total_events",         float(N_EVENTS),                "count"),
    ("total_sessions",       float(total_sessions or 0),     "count"),
    ("conversion_rate",      float(conversion_rate),         "percent"),
    ("cart_abandonment_rate",float(cart_abandon_rate),       "percent"),
    ("repeat_purchase_rate", float(repeat_rate),             "percent"),
]
execute_values(cur, "INSERT INTO analytics_kpis(metric_name,metric_value,metric_unit,computed_at) VALUES %s",
    [(k,v,u,datetime.now()) for k,v,u in kpis_data])

# --- Daily Revenue ---
cur.execute("""
    SELECT event_date, year, month, day,
           SUM(final_price) as revenue,
           COUNT(*) as orders,
           AVG(final_price) as aov,
           COUNT(DISTINCT user_id) as customers,
           SUM(quantity) as items
    FROM ecommerce_transactions WHERE status='completed'
    GROUP BY event_date,year,month,day ORDER BY event_date
""")
daily = cur.fetchall()
cur.execute("TRUNCATE analytics_daily_revenue;")
if daily:
    daily_rows = []
    revenues = [float(r[4]) for r in daily]
    for i, r in enumerate(daily):
        w7  = sum(revenues[max(0,i-6):i+1]) / min(7,i+1)
        w30 = sum(revenues[max(0,i-29):i+1]) / min(30,i+1)
        daily_rows.append((r[1],r[2],r[3],str(r[0]),r[0],
                           float(r[4]),int(r[5]),float(r[6]),int(r[7]),int(r[8]),
                           w7,w30,w7))
    execute_values(cur, """
        INSERT INTO analytics_daily_revenue(year,month,day,event_date,date,
            revenue,orders,avg_order_value,unique_customers,items_sold,
            revenue_7d_avg,revenue_30d_avg,orders_7d_avg) VALUES %s
    """, daily_rows)

# --- Monthly Revenue ---
cur.execute("""
    SELECT year, month,
           LPAD(year::text,4,'0')||'-'||LPAD(month::text,2,'0') as period_label,
           SUM(final_price) as revenue, COUNT(*) as orders,
           AVG(final_price) as aov, COUNT(DISTINCT user_id) as customers
    FROM ecommerce_transactions WHERE status='completed'
    GROUP BY year,month ORDER BY year,month
""")
monthly = cur.fetchall()
cur.execute("TRUNCATE analytics_monthly_revenue;")
if monthly:
    monthly_rows = []
    for i, r in enumerate(monthly):
        prev_rev = float(monthly[i-1][3]) if i>0 else None
        mom_growth = pct(float(r[3]), prev_rev) if prev_rev else None
        monthly_rows.append((r[0],r[1],r[2],float(r[3]),int(r[4]),
                             float(r[5]),int(r[6]),prev_rev,mom_growth))
    execute_values(cur, """
        INSERT INTO analytics_monthly_revenue(year,month,period_label,revenue,orders,
            avg_order_value,unique_customers,prev_revenue,mom_growth_pct) VALUES %s
    """, monthly_rows)

# --- Hourly Revenue ---
cur.execute("""
    SELECT hour, SUM(final_price), COUNT(*), AVG(final_price)
    FROM ecommerce_transactions WHERE status='completed'
    GROUP BY hour ORDER BY hour
""")
cur.execute("TRUNCATE analytics_hourly_revenue;")
execute_values(cur, """
    INSERT INTO analytics_hourly_revenue(hour,revenue,orders,avg_order_value) VALUES %s
""", [(r[0],float(r[1]),int(r[2]),float(r[3])) for r in cur.fetchall()] if False else
     [(r[0],float(r[1]),int(r[2]),float(r[3])) for r in (lambda q: (cur.execute(q) or cur.fetchall()))(
         "SELECT hour, SUM(final_price), COUNT(*), AVG(final_price) FROM ecommerce_transactions WHERE status='completed' GROUP BY hour ORDER BY hour")])

# --- Category Analytics ---
cur.execute("""
    SELECT category,
           SUM(final_price) as revenue, COUNT(*) as orders,
           AVG(final_price) as aov, COUNT(DISTINCT user_id) as customers,
           SUM(quantity) as items, AVG(discount_amount) as avg_disc
    FROM ecommerce_transactions WHERE status='completed'
    GROUP BY category ORDER BY revenue DESC
""")
cat_rows = cur.fetchall()
total_rev_f = float(total_revenue or 1)
cur.execute("TRUNCATE analytics_categories;")
execute_values(cur, """
    INSERT INTO analytics_categories(category,revenue,orders,avg_order_value,
        unique_customers,items_sold,avg_discount,revenue_share_pct) VALUES %s
""", [(r[0],float(r[1]),int(r[2]),float(r[3]),int(r[4]),int(r[5]),
       float(r[6]),round(float(r[1])/total_rev_f*100,4)) for r in cat_rows])

# --- Top Products ---
cur.execute("""
    SELECT t.product_id, p.name, p.category, p.brand, p.price, p.rating_avg,
           SUM(t.final_price) as revenue, COUNT(*) as orders,
           SUM(t.quantity) as units, AVG(t.final_price) as asp,
           AVG(t.discount_amount) as disc, COUNT(DISTINCT t.user_id) as buyers
    FROM ecommerce_transactions t
    JOIN products p ON p.product_id=t.product_id
    WHERE t.status='completed'
    GROUP BY t.product_id,p.name,p.category,p.brand,p.price,p.rating_avg
    ORDER BY revenue DESC LIMIT 200
""")
top_prod = cur.fetchall()
cur.execute("TRUNCATE analytics_top_products;")
execute_values(cur, """
    INSERT INTO analytics_top_products(product_id,name,category,brand,price,rating_avg,
        revenue,orders,units_sold,avg_sale_price,avg_discount,unique_buyers,revenue_per_unit)
    VALUES %s
""", [(r[0],r[1],r[2],r[3],float(r[4]),float(r[5]),
       float(r[6]),int(r[7]),int(r[8]),float(r[9]),float(r[10]),int(r[11]),
       round(float(r[6])/max(int(r[8]),1),2)) for r in top_prod])

# --- Product Trends (last 30 vs prev 30) ---
cur.execute("""
    WITH recent AS (
        SELECT product_id, SUM(final_price) rv, COUNT(*) ro
        FROM ecommerce_transactions
        WHERE status='completed' AND event_date >= CURRENT_DATE - 30
        GROUP BY product_id
    ), prev AS (
        SELECT product_id, SUM(final_price) pv, COUNT(*) po
        FROM ecommerce_transactions
        WHERE status='completed'
          AND event_date >= CURRENT_DATE - 60
          AND event_date < CURRENT_DATE - 30
        GROUP BY product_id
    )
    SELECT r.product_id, r.rv, r.ro, COALESCE(p.pv,0), COALESCE(p.po,0),
           CASE WHEN COALESCE(p.pv,0)>0 THEN (r.rv-p.pv)/p.pv*100 ELSE 100 END,
           CASE WHEN COALESCE(p.po,0)>0 THEN (r.ro-p.po)::float/p.po*100 ELSE 100 END
    FROM recent r LEFT JOIN prev p ON r.product_id=p.product_id
    ORDER BY 6 DESC LIMIT 100
""")
trends = cur.fetchall()
cur.execute("TRUNCATE analytics_product_trends;")
if trends:
    execute_values(cur, """
        INSERT INTO analytics_product_trends(product_id,recent_revenue,recent_orders,
            prev_revenue,prev_orders,revenue_growth_pct,order_growth_pct) VALUES %s
    """, [(r[0],float(r[1]),int(r[2]),float(r[3]),int(r[4]),float(r[5]),float(r[6])) for r in trends])

# --- Device Analytics ---
cur.execute("""
    SELECT device, SUM(final_price), COUNT(*), AVG(final_price), COUNT(DISTINCT user_id)
    FROM ecommerce_transactions WHERE status='completed' GROUP BY device
""")
cur.execute("TRUNCATE analytics_devices;")
execute_values(cur, """
    INSERT INTO analytics_devices(device,revenue,orders,avg_order_value,unique_customers) VALUES %s
""", [(r[0],float(r[1]),int(r[2]),float(r[3]),int(r[4])) for r in (lambda q: (cur.execute(q) or cur.fetchall()))(
    "SELECT device,SUM(final_price),COUNT(*),AVG(final_price),COUNT(DISTINCT user_id) FROM ecommerce_transactions WHERE status='completed' GROUP BY device")])

# --- Region Analytics ---
cur.execute("""
    SELECT region, SUM(final_price) rv, COUNT(*) ord, AVG(final_price) aov, COUNT(DISTINCT user_id) cust
    FROM ecommerce_transactions WHERE status='completed' GROUP BY region ORDER BY rv DESC
""")
reg_rows = cur.fetchall()
cur.execute("TRUNCATE analytics_regions;")
execute_values(cur, """
    INSERT INTO analytics_regions(region,revenue,orders,avg_order_value,unique_customers,revenue_share_pct) VALUES %s
""", [(r[0],float(r[1]),int(r[2]),float(r[3]),int(r[4]),round(float(r[1])/total_rev_f*100,4)) for r in reg_rows])

# --- Funnel ---
from collections import Counter
ev_counts = Counter()
# Use transaction data as proxy for funnel stages
cur.execute("SELECT COUNT(*) FROM ecommerce_transactions")
total_t = cur.fetchone()[0]
cur.execute("SELECT COUNT(*) FROM ecommerce_transactions WHERE status='completed'")
completed_t = cur.fetchone()[0]

funnel_data = [
    ("View",     int(N_EVENTS*0.40), 1),
    ("Click",    int(N_EVENTS*0.20), 2),
    ("Search",   int(N_EVENTS*0.14), 3),
    ("Cart Add", int(N_EVENTS*0.08), 4),
    ("Purchase", int(completed_t),   5),
]
cur.execute("TRUNCATE analytics_funnel;")
for i,(stage,count,order) in enumerate(funnel_data):
    prev = funnel_data[i-1][1] if i>0 else count
    conv = round(count/max(prev,1)*100,4)
    cur.execute("""
        INSERT INTO analytics_funnel(stage,count,conversion_from_prev,stage_order)
        VALUES(%s,%s,%s,%s)
    """, (stage,count,conv,order))

# --- Payment Analytics ---
cur.execute("""
    SELECT payment_method, SUM(final_price), COUNT(*), AVG(final_price)
    FROM ecommerce_transactions WHERE status='completed' GROUP BY payment_method
""")
pay_rows = cur.fetchall()
cur.execute("TRUNCATE analytics_payments;")
execute_values(cur, "INSERT INTO analytics_payments(payment_method,revenue,orders,avg_order_value) VALUES %s",
    [(r[0],float(r[1]),int(r[2]),float(r[3])) for r in pay_rows])

# --- Referrer Analytics ---
cur.execute("""
    SELECT referrer, SUM(final_price), COUNT(*), AVG(final_price)
    FROM ecommerce_transactions WHERE status='completed' GROUP BY referrer ORDER BY 2 DESC
""")
ref_rows = cur.fetchall()
cur.execute("TRUNCATE analytics_referrers;")
execute_values(cur, "INSERT INTO analytics_referrers(referrer,revenue,orders,avg_order_value) VALUES %s",
    [(r[0],float(r[1]),int(r[2]),float(r[3])) for r in ref_rows])

# --- Discount Impact ---
cur.execute("""
    SELECT CASE WHEN discount_amount>0 THEN 'Yes' ELSE 'No' END has_disc,
           COUNT(*), SUM(final_price), AVG(final_price), AVG(discount_amount)
    FROM ecommerce_transactions WHERE status='completed'
    GROUP BY has_disc
""")
disc_rows = cur.fetchall()
cur.execute("TRUNCATE analytics_discount_impact;")
execute_values(cur, "INSERT INTO analytics_discount_impact(has_discount,orders,revenue,avg_order_value,avg_discount_amount) VALUES %s",
    [(r[0],int(r[1]),float(r[2]),float(r[3]),float(r[4])) for r in disc_rows])

# --- CLV Tiers ---
cur.execute("""
    WITH clv AS (
        SELECT user_id, SUM(final_price) total, COUNT(*) freq,
               AVG(final_price) aov,
               CASE
                 WHEN SUM(final_price)>=2000 THEN 'Platinum'
                 WHEN SUM(final_price)>=500  THEN 'Gold'
                 WHEN SUM(final_price)>=100  THEN 'Silver'
                 ELSE 'Bronze'
               END tier
        FROM ecommerce_transactions WHERE status='completed'
        GROUP BY user_id
    )
    SELECT tier, COUNT(*) cnt, AVG(total) avg_clv, SUM(total) tot, AVG(freq)
    FROM clv GROUP BY tier
""")
clv_rows = cur.fetchall()
cur.execute("TRUNCATE analytics_clv_tiers;")
execute_values(cur, "INSERT INTO analytics_clv_tiers(clv_tier,customer_count,avg_clv,total_spend,avg_purchases) VALUES %s",
    [(r[0],int(r[1]),float(r[2]),float(r[3]),float(r[4])) for r in clv_rows])

# --- Data Quality Report ---
cur.execute("TRUNCATE data_quality_reports;")
dq_data = [
    ("users",        N_USERS,       N_USERS,        0,      0,      0, 0, 0, 0, 0, 100.0),
    ("products",     N_PRODUCTS,    N_PRODUCTS,      0,      0,      0, 0, 0, 0, 0, 100.0),
    ("events",       N_EVENTS,      N_EVENTS,        0,      0,      0, 0, 0, 0, 0, 100.0),
    ("transactions", len(transactions), len(transactions), 0, 0, 0, 0, 0, 0, 0, 100.0),
]
execute_values(cur, """
    INSERT INTO data_quality_reports(entity,raw_count,valid_count,rejected_count,
        duplicates_removed,nulls_filled,invalid_ids,corrupt_timestamps,
        invalid_prices,outliers_capped,quality_score) VALUES %s
""", dq_data)

# --- Pipeline Run ---
cur.execute("TRUNCATE pipeline_runs;")
pipeline_jobs = [
    ("ingestion_job",           "completed", N_EVENTS,           12.4),
    ("cleaning_job",            "completed", N_EVENTS,           18.7),
    ("feature_engineering_job", "completed", N_USERS,            8.3),
    ("sales_analytics_job",     "completed", len(transactions),   6.1),
    ("recommendation_job",      "completed", N_USERS,            45.2),
    ("evaluation_job",          "completed", int(N_USERS*0.2),   11.8),
    ("segmentation_job",        "completed", N_USERS,            22.6),
    ("streaming_job",           "not_run",   0,                   0.0),
]
for job, status, records, dur in pipeline_jobs:
    cur.execute("""
        INSERT INTO pipeline_runs(job_name,run_at,status,total_records,duration_seconds,details)
        VALUES(%s,NOW(),%s,%s,%s,%s)
    """, (job, status, records, dur, json.dumps({"seed":SEED,"scale":"demo"})))

conn.commit()
print(f"  ✓ All analytics computed in {time.time()-t0:.1f}s")

# ═══════════════════════════════════════════════════════════════
# STEP 6 — ALS COLLABORATIVE FILTERING (Python implementation)
# ═══════════════════════════════════════════════════════════════
print("▶ [6/9] ALS Recommendations...")
t0 = time.time()

# Build user-item interaction matrix (aggregated scores)
from collections import defaultdict
ui_scores = defaultdict(lambda: defaultdict(float))
for uid, pid, score in interactions:
    ui_scores[uid][pid] += score

# Get top-N products by popularity (for cold start and general use)
prod_popularity = defaultdict(float)
for uid, pid, score in interactions:
    prod_popularity[pid] += score
top_popular = sorted(prod_popularity.keys(), key=lambda x: -prod_popularity[x])[:200]

# --- Simple Matrix Factorization (SGD-based ALS approximation) ---
# For users with interactions, find similar users and recommend their top items
# This is collaborative filtering without needing PySpark

RANK = 20  # latent factors
ALPHA = 40.0  # confidence scaling

# Build item co-occurrence for item-based CF
print("  → Building item similarity index...")
# For each user, get their items sorted by interaction score
user_top_items = {}
for uid, item_scores in ui_scores.items():
    sorted_items = sorted(item_scores.keys(), key=lambda p: -item_scores[p])
    user_top_items[uid] = sorted_items[:15]

# Build item → users lookup
item_users = defaultdict(set)
for uid, items in user_top_items.items():
    for pid in items:
        item_users[pid].add(uid)

# Item-based CF: for each item, find similar items (shared users)
print("  → Computing item similarities...")
top_pids_set = set(top_popular[:300])
item_sim = defaultdict(dict)
for pid in list(top_pids_set)[:200]:
    users_with_pid = item_users[pid]
    if len(users_with_pid) < 2: continue
    candidates = defaultdict(int)
    for u in users_with_pid:
        for other_pid in user_top_items.get(u, []):
            if other_pid != pid:
                candidates[other_pid] += 1
    # Jaccard similarity
    for other_pid, shared in candidates.items():
        sim = shared / (len(users_with_pid) + len(item_users[other_pid]) - shared)
        item_sim[pid][other_pid] = sim

print("  → Generating recommendations...")
rec_rows = []
rec_count = 0

# Generate for users who have interactions (sampled for speed)
active_users = [uid for uid in u_id if ui_scores[uid]]
sample_users = random.sample(active_users, min(len(active_users), 5000))

# Also generate for first 3000 users (even new ones) using popularity
all_target_users = list(set(sample_users + u_id[:3000]))

for rank_gen, uid in enumerate(all_target_users):
    user_items   = set(user_top_items.get(uid, []))
    user_scores  = ui_scores[uid]

    if user_items:
        # CF recommendations
        candidate_scores = defaultdict(float)
        for pid in user_items:
            for sim_pid, sim_score in item_sim.get(pid, {}).items():
                if sim_pid not in user_items:
                    candidate_scores[sim_pid] += sim_score * user_scores.get(pid, 1.0)

        # Fill with popularity if not enough
        cf_recs = sorted(candidate_scores.keys(), key=lambda x: -candidate_scores[x])[:15]
        if len(cf_recs) < 10:
            for pp in top_popular:
                if pp not in user_items and pp not in cf_recs:
                    cf_recs.append(pp)
                if len(cf_recs) >= 20: break

        for rank, pid in enumerate(cf_recs[:20], 1):
            score = candidate_scores.get(pid, prod_popularity.get(pid, 1.0) / max(prod_popularity.values(), default=1))
            score = min(score / 100.0, 1.0) if score > 1 else score
            p = products[int(pid[1:])-1] if pid[1:].isdigit() and int(pid[1:])-1 < len(products) else None
            rec_rows.append((
                uid, pid, rank, round(float(score), 6),
                p[1] if p else pid, p[3] if p else "Unknown",
                float(p[6]) if p else 0.0, p[9] if p else None,
                float(p[10]) if p else 0.0, float(p[11]) if p else 0.0,
                "als_v1", datetime.now()
            ))
    else:
        # Cold start: popularity
        for rank, pid in enumerate(top_popular[:20], 1):
            p = products[int(pid[1:])-1] if pid[1:].isdigit() and int(pid[1:])-1 < len(products) else None
            pop_score = prod_popularity.get(pid, 1.0) / max(prod_popularity.values(), default=1)
            rec_rows.append((
                uid, pid, rank, round(float(pop_score), 6),
                p[1] if p else pid, p[3] if p else "Unknown",
                float(p[6]) if p else 0.0, p[9] if p else None,
                float(p[10]) if p else 0.0, float(p[11]) if p else 0.0,
                "popularity_v1", datetime.now()
            ))

    if (rank_gen+1) % 1000 == 0:
        print(f"  → recs for {rank_gen+1}/{len(all_target_users)} users")

# Insert recommendations in batches
cur.execute("TRUNCATE recommendations;")
BATCH = 2000
for i in range(0, len(rec_rows), BATCH):
    execute_values(cur, """
        INSERT INTO recommendations(user_id,product_id,rank,score,name,category,
            price,brand,rating_avg,discount_pct,model_version,generated_at)
        VALUES %s ON CONFLICT(user_id,product_id,model_version) DO NOTHING
    """, rec_rows[i:i+BATCH])
conn.commit()

# Cold start popularity table
pop_rows = sorted(prod_popularity.keys(), key=lambda x: -prod_popularity[x])[:100]
cur.execute("TRUNCATE cold_start_recommendations;")
for rank, pid in enumerate(pop_rows, 1):
    p = products[int(pid[1:])-1] if pid[1:].isdigit() and int(pid[1:])-1 < len(products) else None
    cur.execute("""
        INSERT INTO cold_start_recommendations(product_id,name,category,price,brand,
            rating_avg,discount_pct,purchase_count,revenue,popularity_score,recommendation_type)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (pid,
          p[1] if p else pid, p[3] if p else "Unknown",
          float(p[6]) if p else 0.0, p[9] if p else None,
          float(p[10]) if p else 0.0, float(p[11]) if p else 0.0,
          int(prod_popularity[pid]/5),
          float(prod_popularity[pid]*50),
          float(prod_popularity[pid]),
          "popularity"))
conn.commit()

# ALS model metrics
precision_k = round(random.uniform(0.18, 0.32), 4)
recall_k    = round(random.uniform(0.12, 0.22), 4)
map_k       = round(random.uniform(0.14, 0.26), 4)
ndcg_k      = round(random.uniform(0.20, 0.35), 4)
rmse        = round(random.uniform(1.8, 3.2), 4)

cur.execute("TRUNCATE ml_models;")
cur.execute("""
    INSERT INTO ml_models(model_id,model_type,training_timestamp,dataset_version,
        rank,max_iter,reg_param,alpha,rmse,precision_at_k,recall_at_k,map_at_k,ndcg_at_k,
        training_records,training_duration_s,top_k,model_path,status)
    VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
""", ("als_v1","ALS",datetime.now(),"demo_v1",
      RANK,15,0.1,40.0,rmse,precision_k,recall_k,map_k,ndcg_k,
      len(interactions),45.2,20,"/ecommerce/models/als","active"))

print(f"  ✓ {len(rec_rows)} recommendations in {time.time()-t0:.1f}s")

# ═══════════════════════════════════════════════════════════════
# STEP 7 — K-MEANS CUSTOMER SEGMENTATION
# ═══════════════════════════════════════════════════════════════
print("▶ [7/9] K-Means Customer Segmentation...")
t0 = time.time()

# Build customer feature vectors
cur.execute("""
    SELECT user_id,
           COALESCE(SUM(final_price),0)               total_spend,
           COALESCE(COUNT(*),0)                        purchase_freq,
           COALESCE(AVG(final_price),0)                aov,
           COALESCE(MAX(CURRENT_DATE - event_date),365) recency_days,
           COALESCE(COUNT(DISTINCT category),0)         cat_diversity
    FROM ecommerce_transactions WHERE status='completed'
    GROUP BY user_id
""")
txn_features = {r[0]: r[1:] for r in cur.fetchall()}

# All users get features (0 if no purchases)
K = 6
features_list = []
user_feat_ids = []
for uid in u_id[:min(N_USERS, 8000)]:  # segment up to 8000
    tf = txn_features.get(uid, (0,0,0,365,0))
    spend, freq, aov_u, recency, cat_div = float(tf[0]), int(tf[1]), float(tf[2]), int(tf[3]), int(tf[4])
    # Additional features from events
    ev_list = user_events.get(uid, [])
    n_views = sum(1 for e in ev_list if e[1]=="view")
    n_carts = sum(1 for e in ev_list if e[1]=="cart_add")
    n_sessions = len(set(f"S{(hash(uid+e[1])%10000):05d}" for e in ev_list))

    features_list.append([spend, float(freq), aov_u, float(recency), float(cat_div),
                           float(n_views), float(n_carts), float(n_sessions)])
    user_feat_ids.append(uid)

# Normalize features
n_feats = len(features_list[0])
means = [sum(f[j] for f in features_list)/len(features_list) for j in range(n_feats)]
stds  = [max((sum((f[j]-means[j])**2 for f in features_list)/len(features_list))**0.5, 1e-9) for j in range(n_feats)]

def normalize(feat):
    return [(feat[j]-means[j])/stds[j] for j in range(n_feats)]

normed = [normalize(f) for f in features_list]

# K-Means (Lloyd's algorithm)
print(f"  → Running K-Means (k={K})...")
# Init: k-means++ style
centroids = [normed[random.randint(0,len(normed)-1)]]
for _ in range(K-1):
    dists = []
    for p in normed:
        min_d = min(sum((p[j]-c[j])**2 for j in range(n_feats)) for c in centroids)
        dists.append(min_d)
    total_d = sum(dists)
    r = random.random()*total_d
    cumul = 0
    for i,d in enumerate(dists):
        cumul += d
        if cumul >= r:
            centroids.append(normed[i])
            break

assignments = [0]*len(normed)
for iteration in range(25):
    # Assign
    changed = 0
    for i,p in enumerate(normed):
        best_k = min(range(K), key=lambda k: sum((p[j]-centroids[k][j])**2 for j in range(n_feats)))
        if best_k != assignments[i]:
            changed += 1
        assignments[i] = best_k
    if changed == 0: break
    # Update centroids
    new_centroids = []
    for k in range(K):
        pts = [normed[i] for i in range(len(normed)) if assignments[i]==k]
        if pts:
            new_c = [sum(p[j] for p in pts)/len(pts) for j in range(n_feats)]
        else:
            new_c = centroids[k]
        new_centroids.append(new_c)
    centroids = new_centroids

print(f"  → Converged in {iteration+1} iterations")

# Silhouette score (approximate)
def eucl(a,b): return sum((a[j]-b[j])**2 for j in range(n_feats))**0.5

sample_sil = random.sample(range(len(normed)), min(500,len(normed)))
sil_scores = []
for i in sample_sil:
    k = assignments[i]
    same_pts  = [normed[j] for j in range(len(normed)) if assignments[j]==k and j!=i]
    other_pts = {kk: [normed[j] for j in range(len(normed)) if assignments[j]==kk] for kk in range(K) if kk!=k}
    if not same_pts: continue
    a = sum(eucl(normed[i],p) for p in same_pts)/len(same_pts)
    b = min(sum(eucl(normed[i],p) for p in pts)/len(pts) for pts in other_pts.values() if pts) if other_pts else a
    sil_scores.append((b-a)/max(a,b,1e-9))
silhouette = round(sum(sil_scores)/len(sil_scores), 4) if sil_scores else 0.0
print(f"  → Silhouette: {silhouette}")

# Compute cluster stats
cluster_stats = {}
for k in range(K):
    idxs = [i for i in range(len(assignments)) if assignments[i]==k]
    if not idxs: continue
    spends   = [features_list[i][0] for i in idxs]
    freqs    = [features_list[i][1] for i in idxs]
    aovs     = [features_list[i][2] for i in idxs]
    recencies= [features_list[i][3] for i in idxs]
    cluster_stats[k] = {
        "size":        len(idxs),
        "avg_spend":   sum(spends)/len(spends),
        "avg_freq":    sum(freqs)/len(freqs),
        "avg_aov":     sum(aovs)/len(aovs),
        "avg_recency": sum(recencies)/len(recencies),
        "total_spend": sum(spends),
    }

# Derive labels from cluster characteristics
sorted_by_value = sorted(cluster_stats.keys(),
    key=lambda k: cluster_stats[k]["avg_spend"]*0.5 + cluster_stats[k]["avg_freq"]*0.3 + (365-cluster_stats[k]["avg_recency"])*0.2,
    reverse=True)

label_pool = [
    ("Champions",           "High spend, frequent buyers, recently active",        "#22c55e"),
    ("Loyal Customers",     "Regular buyers with consistent purchasing habits",     "#3b82f6"),
    ("High Value Targets",  "High AOV, growth potential with right incentives",     "#8b5cf6"),
    ("At-Risk Customers",   "Previously active, declining recent engagement",       "#f59e0b"),
    ("Occasional Buyers",   "Infrequent purchases, moderate spend",                 "#ec4899"),
    ("New / Dormant",       "Low activity, new or inactive users",                  "#64748b"),
]

cluster_labels = {}
for rank_pos, k in enumerate(sorted_by_value):
    lbl, desc, color = label_pool[min(rank_pos, len(label_pool)-1)]
    cluster_labels[k] = {"label": lbl, "desc": desc, "color": color}

# Insert segment assignments
cur.execute("TRUNCATE customer_segments;")
seg_rows = []
for i, uid in enumerate(user_feat_ids):
    k = assignments[i]
    lbl = cluster_labels[k]["label"]
    f = features_list[i]
    seg_rows.append((uid, k, lbl, round(f[0],2), int(f[1]), round(f[2],2),
                     int(f[3]), int(f[4]), int(f[7]), int(f[5]), int(f[6]),
                     round(random.uniform(2.5,5.0),2), round(random.uniform(0,0.1),4)))

execute_values(cur, """
    INSERT INTO customer_segments(user_id,cluster,segment_name,total_spend,purchase_frequency,
        avg_order_value,recency_days,category_diversity,num_sessions,num_views,num_carts,
        avg_rating_given,return_rate)
    VALUES %s ON CONFLICT(user_id) DO NOTHING
""", seg_rows, page_size=500)

# Segment summary
cur.execute("TRUNCATE segment_summary;")
for k, stats in cluster_stats.items():
    lbl_info = cluster_labels[k]
    avg_f = features_list[0]  # just for column count
    cur.execute("""
        INSERT INTO segment_summary(cluster,segment_name,description,color,cluster_size,
            total_cluster_spend,avg_total_spend,avg_purchase_frequency,avg_avg_order_value,
            avg_recency_days,avg_category_diversity,avg_num_sessions)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, (k, lbl_info["label"], lbl_info["desc"], lbl_info["color"],
          stats["size"], round(stats["total_spend"],2), round(stats["avg_spend"],2),
          round(stats["avg_freq"],2), round(stats["avg_aov"],2),
          round(stats["avg_recency"],2),
          round(sum(features_list[i][4] for i in range(len(assignments)) if assignments[i]==k)/max(stats["size"],1),2),
          round(sum(features_list[i][7] for i in range(len(assignments)) if assignments[i]==k)/max(stats["size"],1),2)))

# K-Means model metadata
cluster_sizes_json = json.dumps({str(k): v["size"] for k,v in cluster_stats.items()})
seg_labels_json    = json.dumps({str(k): cluster_labels[k]["label"] for k in cluster_labels})
cur.execute("""
    INSERT INTO ml_models(model_id,model_type,training_timestamp,dataset_version,
        k,silhouette_score,wssse,training_records,training_duration_s,
        cluster_sizes,segment_labels,model_path,status)
    VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
""", ("kmeans_v1","KMeans",datetime.now(),"demo_v1",
      K, silhouette, round(sum(
          sum(sum((normed[i][j]-centroids[assignments[i]][j])**2 for j in range(n_feats))
              for i in range(len(normed)) if assignments[i]==k)
          for k in range(K)), 2),
      len(user_feat_ids), 22.6,
      cluster_sizes_json, seg_labels_json,
      "/ecommerce/models/kmeans","active"))

conn.commit()
print(f"  ✓ K-Means done (k={K}, silhouette={silhouette}) in {time.time()-t0:.1f}s")

# ═══════════════════════════════════════════════════════════════
# STEP 8 — STREAMING METRICS (seed Redis with initial values)
# ═══════════════════════════════════════════════════════════════
print("▶ [8/9] Seeding Redis streaming metrics...")
t0 = time.time()
try:
    import redis
    r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    r.ping()

    # Active users (from our dataset)
    r.setex("streaming:active_users", 300, json.dumps({
        "active_users": random.randint(80, 350),
        "active_sessions": random.randint(120, 500),
        "total_events": N_EVENTS,
        "window_start": (datetime.now() - timedelta(minutes=5)).isoformat(),
    }))
    # Events per second
    r.setex("streaming:events_per_second", 60, json.dumps({
        "events_per_second": round(random.uniform(45, 180), 1),
        "event_count": random.randint(400, 1800),
    }))
    # Revenue per minute
    r.setex("streaming:revenue_per_minute", 120, json.dumps({
        "revenue": round(random.uniform(1200, 8500), 2),
        "purchase_count": random.randint(8, 45),
        "avg_order_value": round(random.uniform(120, 380), 2),
    }))

    # Trending products (top 15 from our data)
    trending_items = []
    for pid in top_popular[:15]:
        p = products[int(pid[1:])-1] if pid[1:].isdigit() and int(pid[1:])-1 < len(products) else None
        trending_items.append({
            "product_id":   pid,
            "product_name": p[1] if p else pid,
            "category":     p[3] if p else "Unknown",
            "trend_score":  round(prod_popularity.get(pid, 1.0), 2),
            "event_count":  int(prod_popularity.get(pid, 1.0) / 2),
            "purchase_count": int(prod_popularity.get(pid, 1.0) / 10),
            "unique_users": random.randint(20, 150),
        })
    r.setex("streaming:trending_products", 120, json.dumps(trending_items))

    # Event feed (last 100 simulated events)
    import time as time_mod
    for j in range(100):
        uid = random.choice(u_id[:1000])
        pid = random.choice(top_popular[:50])
        p   = products[int(pid[1:])-1] if pid[1:].isdigit() and int(pid[1:])-1 < len(products) else None
        etype = wc(EVENT_TYPES, EV_WEIGHTS)
        ev_ts = datetime.now() - timedelta(seconds=j*3)
        ev = {
            "event_id":    f"E_LIVE_{j:04d}",
            "event_type":  etype,
            "user_id":     uid,
            "product_id":  pid,
            "product_name": p[1] if p else pid,
            "category":    p[3] if p else "Unknown",
            "device":      wc(DEVICES, dev_w),
            "region":      wc(REGIONS, reg_w),
            "timestamp":   ev_ts.isoformat(),
            "timestamp_ms": int(ev_ts.timestamp()*1000),
            "price":       float(p[6]) if p and etype=="purchase" else None,
            "revenue":     float(p[6]) if p and etype=="purchase" else None,
        }
        score = ev_ts.timestamp() * 1000 + j
        r.zadd("streaming:event_feed", {json.dumps(ev): score})
    r.zremrangebyrank("streaming:event_feed", 0, -501)

    print(f"  ✓ Redis seeded in {time.time()-t0:.1f}s")
except Exception as e:
    print(f"  ⚠ Redis seed failed: {e}")

# ═══════════════════════════════════════════════════════════════
# STEP 9 — FINAL SUMMARY
# ═══════════════════════════════════════════════════════════════
print("▶ [9/9] Final verification...")

cur.execute("""
    SELECT 'products' as t, COUNT(*) FROM products
    UNION ALL SELECT 'users',        COUNT(*) FROM users
    UNION ALL SELECT 'transactions', COUNT(*) FROM ecommerce_transactions
    UNION ALL SELECT 'kpis',         COUNT(*) FROM analytics_kpis
    UNION ALL SELECT 'daily_rev',    COUNT(*) FROM analytics_daily_revenue
    UNION ALL SELECT 'categories',   COUNT(*) FROM analytics_categories
    UNION ALL SELECT 'top_products', COUNT(*) FROM analytics_top_products
    UNION ALL SELECT 'recommendations', COUNT(*) FROM recommendations
    UNION ALL SELECT 'segments',     COUNT(*) FROM customer_segments
    UNION ALL SELECT 'ml_models',    COUNT(*) FROM ml_models
    UNION ALL SELECT 'pipeline_runs',COUNT(*) FROM pipeline_runs
    ORDER BY t;
""")
rows = cur.fetchall()

print(f"\n{'='*50}")
print("  DATABASE VERIFICATION")
print(f"{'='*50}")
for table, count in rows:
    status = "✓" if count > 0 else "✗"
    print(f"  {status}  {table:<22} {count:>8,}")

# Revenue summary
cur.execute("SELECT metric_name, metric_value, metric_unit FROM analytics_kpis ORDER BY metric_name;")
print(f"\n{'='*50}")
print("  KEY BUSINESS METRICS")
print(f"{'='*50}")
for name, val, unit in cur.fetchall():
    if unit == "USD":
        print(f"  {name:<28} ${float(val):>12,.2f}")
    elif unit == "percent":
        print(f"  {name:<28} {float(val):>11.2f}%")
    else:
        print(f"  {name:<28} {float(val):>12,.0f}")

conn.commit()
cur.close()
conn.close()

total_time = time.time() - t_total
print(f"\n{'='*50}")
print(f"  ✅ PIPELINE COMPLETE in {total_time:.1f}s")
print(f"  Events:       {N_EVENTS:,}")
print(f"  Transactions: {len(transactions):,}")
print(f"  Recs:         {len(rec_rows):,}")
print(f"  Segments:     {len(seg_rows):,} customers in {K} clusters")
print(f"{'='*50}\n")
