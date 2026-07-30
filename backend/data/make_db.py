"""
Generates a small, realistic synthetic SQLite database: data/company.db
Run: python data/make_db.py
Tables: customers, subscriptions, invoices  (a SaaS-style company)
"""
import sqlite3
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)
DB_PATH = Path(__file__).parent / "company.db"
if DB_PATH.exists():
    DB_PATH.unlink()

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.executescript(
    """
CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    region TEXT NOT NULL,
    signup_date TEXT NOT NULL,
    plan TEXT NOT NULL,
    churned INTEGER NOT NULL DEFAULT 0,
    churn_date TEXT
);

CREATE TABLE subscriptions (
    subscription_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    plan TEXT NOT NULL,
    monthly_price REAL NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT
);

CREATE TABLE invoices (
    invoice_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    amount REAL NOT NULL,
    invoice_date TEXT NOT NULL,
    paid INTEGER NOT NULL DEFAULT 1
);
"""
)

regions = ["North America", "Europe", "APAC", "Latin America"]
plans = {"Starter": 29.0, "Growth": 99.0, "Enterprise": 349.0}
names = [f"Customer {i}" for i in range(1, 201)]

start = date(2023, 1, 1)

for cid, name in enumerate(names, start=1):
    signup = start + timedelta(days=random.randint(0, 700))
    plan = random.choices(list(plans), weights=[0.5, 0.35, 0.15])[0]
    region = random.choice(regions)
    churn_prob = {"North America": 0.18, "Europe": 0.15, "APAC": 0.28, "Latin America": 0.22}[region]
    churned = 1 if random.random() < churn_prob else 0
    churn_date = None
    if churned:
        churn_date = signup + timedelta(days=random.randint(60, 500))
        churn_date = churn_date.isoformat()
    cur.execute(
        "INSERT INTO customers VALUES (?,?,?,?,?,?,?)",
        (cid, name, region, signup.isoformat(), plan, churned, churn_date),
    )
    cur.execute(
        "INSERT INTO subscriptions VALUES (?,?,?,?,?,?)",
        (cid, cid, plan, plans[plan], signup.isoformat(), churn_date),
    )
    # a handful of monthly invoices per customer
    months_active = random.randint(3, 18)
    for m in range(months_active):
        inv_date = signup + timedelta(days=30 * m)
        cur.execute(
            "INSERT INTO invoices (customer_id, amount, invoice_date, paid) VALUES (?,?,?,?)",
            (cid, plans[plan], inv_date.isoformat(), 1 if random.random() > 0.03 else 0),
        )

conn.commit()
conn.close()
print(f"Wrote {DB_PATH} — customers=200, subscriptions=200, invoices≈{200*10}")
