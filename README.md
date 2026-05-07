# 💳 Commercial Card Spend & Engagement Analyser

> End-to-end analytics pipeline on commercial card transaction data — segmenting SME spend by category, geography, and product to surface cross-sell triggers and engagement drop-offs.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-SQLite-003B57?style=flat&logo=sqlite&logoColor=white)
![Tableau](https://img.shields.io/badge/Tableau-Ready-E97627?style=flat&logo=tableau&logoColor=white)
![Chart.js](https://img.shields.io/badge/Dashboard-Chart.js-FF6384?style=flat)
![Status](https://img.shields.io/badge/Status-Portfolio%20Project-10b981?style=flat)

---

## 📌 Project Overview

Banks and financial institutions managing commercial card portfolios face two persistent challenges:

1. **Spend opacity** — RM teams lack granular visibility into *where* SME clients spend, *how* spend evolves month-on-month, and *which categories* signal expansion potential.
2. **Engagement drop-off** — Cards go dormant and churn risk builds silently before relationship managers can intervene.

This project builds an end-to-end analytics solution that addresses both: a Python data pipeline generates and models realistic SME transaction data, SQL analytical views extract structured insights, and an interactive web dashboard surfaces cross-sell signals and engagement health for RM action.

---

## 🏗️ Architecture

```
Raw Data Generation (Python)
        │
        ▼
  SQLite Database
  ┌─────────────────────────────────┐
  │  companies  │  cards  │  txns  │
  └─────────────────────────────────┘
        │
        ▼
  SQL Analytical Views
  ┌─────────────────────────────────────────────┐
  │ vw_company_spend   │ vw_monthly_trend       │
  │ vw_crosssell_signals│ vw_card_utilisation   │
  └─────────────────────────────────────────────┘
        │
        ▼
  Export Layer
  ┌──────────────────┬──────────────────┐
  │  summary.json    │   CSVs / .db     │
  │  (Dashboard)     │   (Tableau)      │
  └──────────────────┴──────────────────┘
        │
        ▼
  Interactive Dashboard (HTML + Chart.js)
```

---

## 📁 Repository Structure

```
commercial-card-analyser/
│
├── python/
│   └── generate_data.py          # Full data pipeline: generate → model → export
│
├── sql/
│   └── analytical_views.sql      # 4 SQL views + 5 analytical queries
│
├── data/
│   ├── commercial_card.db        # SQLite database (auto-generated)
│   ├── companies.csv             # 120 SME companies
│   ├── cards.csv                 # 400 commercial cards
│   ├── transactions.csv          # 18,000 transactions (FY23–24)
│   └── summary.json              # Aggregated KPIs for dashboard
│
├── dashboard/
│   └── index.html                # Interactive analytics dashboard
│
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites
```bash
pip install pandas numpy
```

### Step 1 — Run the data pipeline
```bash
cd python
python generate_data.py
```

This will:
- Generate 120 companies, 400 cards, and 18,000 transactions
- Build a normalised SQLite database at `data/commercial_card.db`
- Create 4 analytical SQL views with business logic
- Export CSVs and `summary.json` for dashboard use

### Step 2 — Open the dashboard
```bash
# Open directly in browser
open dashboard/index.html

# Or serve locally
python -m http.server 8080
# → http://localhost:8080/dashboard/
```

### Step 3 — Connect to Tableau (optional)
1. Open Tableau Desktop
2. Connect → Other Databases (JDBC) → SQLite
3. Point to `data/commercial_card.db`
4. The analytical views (`vw_*`) are ready to use as data sources

---

## 📊 Data Model

### Entity Relationship

```
companies (1) ──── (N) cards (1) ──── (N) transactions
    │                    │
    company_id           card_id (FK)
    industry             company_id (FK)
    geography            card_product
    size_bucket          credit_limit
    annual_revenue_cr    status
```

### Key Dimensions

| Table | Rows | Key Fields |
|-------|------|-----------|
| companies | 120 | industry (10), geography (10), size_bucket (3) |
| cards | 400 | card_product (5), status (Active/Inactive/Suspended) |
| transactions | 18,000 | category (10), txn_month, is_international, is_declined |

### Spend Categories
- Marketing & Ads · Travel & Transport · Professional Services
- Hardware & IT · Software & SaaS · Utilities · Office Supplies
- Meals & Dining · Fuel · Miscellaneous

---

## 🧠 Analytical Views

### `vw_company_spend`
Aggregates spend KPIs per company — total spend, avg transaction value, card count, category diversity, spend-to-revenue ratio, and international transaction percentage.

### `vw_monthly_trend`
Time-series view sliceable by industry, geography, and category. Powers YoY comparison queries and trend charts. Compatible with Tableau date hierarchy drill-down.

### `vw_crosssell_signals`
Rule-based propensity engine that flags each company into one of four cohorts:

| Flag | Trigger Logic | Action |
|------|--------------|--------|
| **High Potential – Upsell** | Single product + spend > ₹5L | Upgrade card tier |
| **Multi-Category – Bundle** | 6+ spend categories + <3 products | Add supplementary card |
| **At Risk – Re-engage** | No transaction in 60+ days | RM outreach call |
| **Forex Card Opportunity** | >5 international transactions | Pitch Forex card |

### `vw_card_utilisation`
Per-card engagement health — utilisation %, days since last transaction, last activity bucket. Used for drop-off analysis and dormancy detection.

---

## 📈 Dashboard Features

The web dashboard (`dashboard/index.html`) is a fully self-contained single-file application with:

| Page | What it shows |
|------|--------------|
| **Overview** | KPI strip, 24-month trend, category donut, geo bar chart, industry breakdown |
| **Spend Analysis** | Category ranking, geography heatmap, industry × category bubble view |
| **Engagement** | Card product mix, drop-off cohort, top segments by spend |
| **Cross-sell Signals** | Cohort counts, opportunity pipeline funnel, at-risk priority table |
| **SQL Queries** | Syntax-highlighted views with tab navigation |
| **Pipeline** | End-to-end architecture walkthrough |

---

## 💡 Key Insights (from synthetic data)

- **Marketing & Ads** is the highest spend category at ₹178.9 Cr (27.9% of portfolio) — indicating potential for spend-linked financing products
- **Hyderabad** leads geography at ₹100 Cr, outpacing Mumbai — suggesting RM resource reallocation opportunity
- **55 of 120 companies** (46%) are flagged as "At Risk" due to >60 days dormancy — highest urgency cohort
- **22 companies** meet the "High Potential – Upsell" threshold with single-product use and >₹5L spend
- Decline rate of **3.99%** is above the 3.5% benchmark, concentrated in Manufacturing and Logistics

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Data Generation | Python, pandas, numpy | Synthetic data pipeline |
| Storage | SQLite | Lightweight relational DB |
| Analytics | SQL (Views, CTEs, Window Functions) | Business logic, KPI extraction |
| Visualisation | HTML, CSS, JavaScript, Chart.js | Interactive dashboard |
| BI Tool Ready | Tableau JDBC | Live connection to .db file |

---

## 📚 Skills Demonstrated

- **Python** — data modelling, randomised distribution generation, SQLite integration, JSON/CSV export
- **SQL** — normalised schema design, multi-table JOINs, analytical views, CTEs, window functions, CASE-WHEN propensity logic
- **Financial Analytics** — spend segmentation, YoY analysis, engagement scoring, cross-sell flagging
- **Dashboard Design** — KPI cards, trend charts, donut/bar/bubble charts, heatmaps, data tables
- **Business Acumen** — RM priority queues, cohort-based action frameworks, decline rate monitoring

---

## 👩‍💻 Author

**Priyanshi**
BCA Final Year · CHRIST (Deemed to be University), Delhi NCR
Data Analytics | Business Analysis | Digital Marketing

---

## 📄 License

This is a portfolio project using fully synthetic data. No real customer or financial data is used.