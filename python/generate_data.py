"""
Commercial Card Spend & Engagement Analyser
Data Generation + Analytics Pipeline
Author: Priyanshi | Portfolio Project
"""

import pandas as pd
import numpy as np
import sqlite3
import json
from datetime import datetime, timedelta
import random
import os

random.seed(42)
np.random.seed(42)

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
N_COMPANIES   = 120
N_CARDS       = 400
N_TXN         = 18000
START_DATE    = datetime(2023, 1, 1)
END_DATE      = datetime(2024, 12, 31)
DB_PATH       = "../data/commercial_card.db"
OUTPUT_DIR    = "../data"

# ─────────────────────────────────────────────
# REFERENCE DATA
# ─────────────────────────────────────────────
INDUSTRIES = ["Retail", "Manufacturing", "IT Services", "Healthcare",
              "Logistics", "Finance", "Education", "Construction", "FMCG", "Media"]

GEOGRAPHIES = ["Delhi NCR", "Mumbai", "Bangalore", "Hyderabad", "Chennai",
               "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Chandigarh"]

SPEND_CATEGORIES = {
    "Travel & Transport": 0.20,
    "Software & SaaS":    0.15,
    "Office Supplies":    0.10,
    "Meals & Dining":     0.12,
    "Marketing & Ads":    0.10,
    "Utilities":          0.08,
    "Professional Services": 0.10,
    "Hardware & IT":      0.08,
    "Fuel":               0.04,
    "Miscellaneous":      0.03,
}

CARD_PRODUCTS = ["Corporate Gold", "SME Platinum", "Business Classic", "Premium Forex", "Fuel & Fleet"]
PRODUCT_LIMITS = {
    "Corporate Gold":     (500000, 2000000),
    "SME Platinum":       (200000, 800000),
    "Business Classic":   (50000,  200000),
    "Premium Forex":      (300000, 1000000),
    "Fuel & Fleet":       (100000, 400000),
}

# ─────────────────────────────────────────────
# GENERATE: COMPANIES
# ─────────────────────────────────────────────
def generate_companies():
    companies = []
    for i in range(N_COMPANIES):
        ind = random.choice(INDUSTRIES)
        geo = random.choice(GEOGRAPHIES)
        size_bucket = random.choice(["Micro", "Small", "Medium"])
        onboard_date = START_DATE - timedelta(days=random.randint(30, 900))
        companies.append({
            "company_id":    f"CO{i+1:04d}",
            "company_name":  f"{geo[:3].upper()}-{ind[:3].upper()}-{i+1:03d} Pvt Ltd",
            "industry":      ind,
            "geography":     geo,
            "size_bucket":   size_bucket,
            "onboard_date":  onboard_date.strftime("%Y-%m-%d"),
            "relationship_manager": f"RM_{random.randint(1,15):02d}",
            "credit_score":  random.randint(600, 850),
            "annual_revenue_cr": round(random.uniform(1, 500), 2),
        })
    return pd.DataFrame(companies)

# ─────────────────────────────────────────────
# GENERATE: CARDS
# ─────────────────────────────────────────────
def generate_cards(companies_df):
    cards = []
    company_ids = companies_df["company_id"].tolist()
    for i in range(N_CARDS):
        product = random.choice(CARD_PRODUCTS)
        lo, hi  = PRODUCT_LIMITS[product]
        co_id   = random.choice(company_ids)
        issue_date = START_DATE - timedelta(days=random.randint(0, 600))
        status = random.choices(["Active", "Inactive", "Suspended"], weights=[0.75, 0.18, 0.07])[0]
        cards.append({
            "card_id":       f"CRD{i+1:05d}",
            "company_id":    co_id,
            "card_product":  product,
            "credit_limit":  round(random.randint(lo, hi) / 1000) * 1000,
            "issue_date":    issue_date.strftime("%Y-%m-%d"),
            "status":        status,
            "cardholder_level": random.choice(["Primary", "Secondary", "Supplementary"]),
        })
    return pd.DataFrame(cards)

# ─────────────────────────────────────────────
# GENERATE: TRANSACTIONS
# ─────────────────────────────────────────────
def generate_transactions(cards_df):
    txns = []
    categories = list(SPEND_CATEGORIES.keys())
    weights    = list(SPEND_CATEGORIES.values())
    active_cards = cards_df[cards_df["status"] == "Active"]["card_id"].tolist()

    date_range = (END_DATE - START_DATE).days

    for i in range(N_TXN):
        card_id   = random.choice(active_cards)
        cat       = random.choices(categories, weights=weights)[0]
        txn_date  = START_DATE + timedelta(days=random.randint(0, date_range))
        # spend amount varies by category
        base = {
            "Travel & Transport": (2000, 80000),
            "Software & SaaS":    (500, 50000),
            "Office Supplies":    (200, 15000),
            "Meals & Dining":     (300, 8000),
            "Marketing & Ads":    (5000, 200000),
            "Utilities":          (1000, 30000),
            "Professional Services": (5000, 150000),
            "Hardware & IT":      (3000, 100000),
            "Fuel":               (500, 10000),
            "Miscellaneous":      (100, 5000),
        }.get(cat, (500, 50000))

        amount = round(random.uniform(*base), 2)
        txns.append({
            "txn_id":       f"TXN{i+1:07d}",
            "card_id":      card_id,
            "txn_date":     txn_date.strftime("%Y-%m-%d"),
            "txn_month":    txn_date.strftime("%Y-%m"),
            "txn_quarter":  f"Q{(txn_date.month-1)//3+1}-{txn_date.year}",
            "category":     cat,
            "amount":       amount,
            "merchant_city": random.choice(GEOGRAPHIES),
            "is_international": random.choices([0,1], weights=[0.85,0.15])[0],
            "is_declined":  random.choices([0,1], weights=[0.96,0.04])[0],
            "reward_points": int(amount * random.uniform(0.5, 2.0)),
        })
    return pd.DataFrame(txns)

# ─────────────────────────────────────────────
# BUILD SQLite DB + ANALYTICAL VIEWS
# ─────────────────────────────────────────────
def build_database(companies, cards, transactions):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    companies.to_sql("companies",    conn, if_exists="replace", index=False)
    cards.to_sql("cards",            conn, if_exists="replace", index=False)
    transactions.to_sql("transactions", conn, if_exists="replace", index=False)

    # Analytical views
    conn.executescript("""
    CREATE VIEW IF NOT EXISTS vw_company_spend AS
    SELECT
        co.company_id, co.company_name, co.industry, co.geography,
        co.size_bucket, co.credit_score, co.annual_revenue_cr,
        COUNT(DISTINCT t.txn_id)    AS total_txns,
        ROUND(SUM(t.amount),2)      AS total_spend,
        ROUND(AVG(t.amount),2)      AS avg_txn_value,
        COUNT(DISTINCT t.card_id)   AS active_cards,
        COUNT(DISTINCT t.category)  AS category_diversity,
        MAX(t.txn_date)             AS last_txn_date,
        ROUND(SUM(t.amount) / co.annual_revenue_cr, 4) AS spend_to_revenue_ratio
    FROM companies co
    LEFT JOIN cards ca ON co.company_id = ca.company_id
    LEFT JOIN transactions t ON ca.card_id = t.card_id AND t.is_declined = 0
    GROUP BY co.company_id;

    CREATE VIEW IF NOT EXISTS vw_monthly_trend AS
    SELECT
        t.txn_month,
        co.industry,
        co.geography,
        t.category,
        COUNT(t.txn_id)       AS txn_count,
        ROUND(SUM(t.amount),2) AS total_spend,
        COUNT(DISTINCT ca.company_id) AS active_companies
    FROM transactions t
    JOIN cards ca ON t.card_id = ca.card_id
    JOIN companies co ON ca.company_id = co.company_id
    WHERE t.is_declined = 0
    GROUP BY t.txn_month, co.industry, co.geography, t.category;

    CREATE VIEW IF NOT EXISTS vw_crosssell_signals AS
    SELECT
        co.company_id, co.company_name, co.industry, co.geography,
        co.size_bucket,
        COUNT(DISTINCT ca.card_product) AS products_held,
        GROUP_CONCAT(DISTINCT ca.card_product) AS products_list,
        ROUND(SUM(t.amount),2) AS total_spend,
        COUNT(DISTINCT t.category) AS category_diversity,
        MAX(t.txn_date) AS last_txn_date,
        CASE
            WHEN COUNT(DISTINCT ca.card_product) = 1 AND SUM(t.amount) > 500000 THEN 'High Potential - Upsell'
            WHEN COUNT(DISTINCT t.category) >= 6 AND COUNT(DISTINCT ca.card_product) < 3 THEN 'Multi-Category - Bundle'
            WHEN MAX(t.txn_date) < date('now','-60 days') THEN 'At Risk - Re-engage'
            WHEN SUM(t.is_international) > 5 THEN 'Forex Card Opportunity'
            ELSE 'Monitor'
        END AS crosssell_flag
    FROM companies co
    JOIN cards ca ON co.company_id = ca.company_id
    LEFT JOIN transactions t ON ca.card_id = t.card_id AND t.is_declined = 0
    GROUP BY co.company_id;
    """)
    conn.commit()
    conn.close()
    print(f"✅ Database created at {DB_PATH}")

# ─────────────────────────────────────────────
# EXPORT SUMMARY JSON (for dashboard)
# ─────────────────────────────────────────────
def export_summary_json(companies, cards, transactions):
    conn = sqlite3.connect(DB_PATH)

    # KPIs
    total_spend  = transactions[transactions["is_declined"]==0]["amount"].sum()
    total_txns   = len(transactions[transactions["is_declined"]==0])
    active_cos   = len(companies)
    avg_txn      = transactions[transactions["is_declined"]==0]["amount"].mean()
    decline_rate = transactions["is_declined"].mean() * 100

    # Spend by category
    cat_spend = transactions[transactions["is_declined"]==0].groupby("category")["amount"].sum().reset_index()
    cat_spend.columns = ["category","total_spend"]
    cat_spend = cat_spend.sort_values("total_spend", ascending=False)

    # Spend by geography (join needed)
    merged = transactions.merge(cards[["card_id","company_id"]], on="card_id")\
                         .merge(companies[["company_id","geography","industry"]], on="company_id")
    geo_spend = merged[merged["is_declined"]==0].groupby("geography")["amount"].sum().reset_index()
    geo_spend.columns = ["geography","total_spend"]

    # Monthly trend
    monthly = merged[merged["is_declined"]==0].groupby("txn_month")["amount"].sum().reset_index()
    monthly.columns = ["month","total_spend"]

    # Industry breakdown
    ind_spend = merged[merged["is_declined"]==0].groupby("industry")["amount"].sum().reset_index()
    ind_spend.columns = ["industry","total_spend"]

    # Cross-sell signals
    cs = pd.read_sql("SELECT crosssell_flag, COUNT(*) as count FROM vw_crosssell_signals GROUP BY crosssell_flag", conn)

    summary = {
        "kpis": {
            "total_spend": round(total_spend, 2),
            "total_txns": int(total_txns),
            "active_companies": int(active_cos),
            "avg_txn_value": round(avg_txn, 2),
            "decline_rate_pct": round(decline_rate, 2),
            "active_cards": int(len(cards[cards["status"]=="Active"]))
        },
        "spend_by_category": cat_spend.to_dict(orient="records"),
        "spend_by_geography": geo_spend.sort_values("total_spend", ascending=False).to_dict(orient="records"),
        "monthly_trend": monthly.to_dict(orient="records"),
        "industry_breakdown": ind_spend.sort_values("total_spend", ascending=False).to_dict(orient="records"),
        "crosssell_signals": cs.to_dict(orient="records"),
    }

    with open(f"{OUTPUT_DIR}/summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(f"✅ Summary JSON exported to {OUTPUT_DIR}/summary.json")
    conn.close()

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    print("🔄 Generating companies...")
    companies = generate_companies()
    print("🔄 Generating cards...")
    cards = generate_cards(companies)
    print("🔄 Generating transactions...")
    transactions = generate_transactions(cards)
    print("🔄 Building database...")
    build_database(companies, cards, transactions)
    print("🔄 Exporting summary JSON...")
    export_summary_json(companies, cards, transactions)

    # Also export CSVs
    companies.to_csv(f"{OUTPUT_DIR}/companies.csv", index=False)
    cards.to_csv(f"{OUTPUT_DIR}/cards.csv", index=False)
    transactions.to_csv(f"{OUTPUT_DIR}/transactions.csv", index=False)
    print("✅ CSVs exported.")
    print("\n🎉 Pipeline complete! Data ready for dashboard.")