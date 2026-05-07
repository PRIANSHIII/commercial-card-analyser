-- ============================================================
-- Commercial Card Spend & Engagement Analyser
-- Analytical SQL Views
-- Author: Priyanshi | Portfolio Project
-- Database: SQLite (compatible with Tableau JDBC connector)
-- ============================================================


-- ────────────────────────────────────────────────────────────
-- VIEW 1: Company-level Spend KPIs
-- Purpose: Aggregates all spend metrics per SME company
--          Used in: Overview dashboard, Segmentation page
-- ────────────────────────────────────────────────────────────
CREATE VIEW IF NOT EXISTS vw_company_spend AS
SELECT
    co.company_id,
    co.company_name,
    co.industry,
    co.geography,
    co.size_bucket,
    co.credit_score,
    co.annual_revenue_cr,
    co.relationship_manager,
    co.onboard_date,

    COUNT(DISTINCT t.txn_id)                          AS total_txns,
    ROUND(SUM(t.amount), 2)                           AS total_spend,
    ROUND(AVG(t.amount), 2)                           AS avg_txn_value,
    ROUND(MAX(t.amount), 2)                           AS max_txn_value,
    COUNT(DISTINCT t.card_id)                         AS active_cards,
    COUNT(DISTINCT t.category)                        AS category_diversity,
    MAX(t.txn_date)                                   AS last_txn_date,
    MIN(t.txn_date)                                   AS first_txn_date,
    SUM(t.is_international)                           AS intl_txn_count,
    SUM(t.reward_points)                              AS total_reward_points,
    ROUND(SUM(t.amount) / co.annual_revenue_cr, 4)   AS spend_to_revenue_ratio,
    ROUND(
        CAST(SUM(t.is_international) AS FLOAT) /
        NULLIF(COUNT(t.txn_id), 0) * 100, 2
    )                                                 AS intl_txn_pct

FROM companies co
LEFT JOIN cards ca       ON co.company_id = ca.company_id
LEFT JOIN transactions t ON ca.card_id    = t.card_id
                        AND t.is_declined = 0
GROUP BY co.company_id;


-- ────────────────────────────────────────────────────────────
-- VIEW 2: Monthly Spend Trend
-- Purpose: Time-series aggregation for trend analysis
--          Sliceable by industry, geography, and category
--          Used in: Trend charts, YoY comparison
-- ────────────────────────────────────────────────────────────
CREATE VIEW IF NOT EXISTS vw_monthly_trend AS
SELECT
    t.txn_month,
    t.txn_quarter,
    co.industry,
    co.geography,
    co.size_bucket,
    t.category,

    COUNT(t.txn_id)                       AS txn_count,
    ROUND(SUM(t.amount), 2)               AS total_spend,
    ROUND(AVG(t.amount), 2)               AS avg_spend,
    COUNT(DISTINCT ca.company_id)         AS active_companies,
    COUNT(DISTINCT t.card_id)             AS active_cards,
    SUM(t.is_international)               AS intl_txns,
    SUM(t.reward_points)                  AS reward_points_issued

FROM transactions t
JOIN cards ca      ON t.card_id      = ca.card_id
JOIN companies co  ON ca.company_id  = co.company_id
WHERE t.is_declined = 0
GROUP BY
    t.txn_month,
    t.txn_quarter,
    co.industry,
    co.geography,
    co.size_bucket,
    t.category;


-- ────────────────────────────────────────────────────────────
-- VIEW 3: Cross-sell Signal Flags
-- Purpose: Rule-based propensity engine
--          Segments companies into actionable cohorts
--          Used in: Cross-sell dashboard, RM priority queue
-- ────────────────────────────────────────────────────────────
CREATE VIEW IF NOT EXISTS vw_crosssell_signals AS
SELECT
    co.company_id,
    co.company_name,
    co.industry,
    co.geography,
    co.size_bucket,
    co.relationship_manager,
    co.credit_score,
    co.annual_revenue_cr,

    COUNT(DISTINCT ca.card_product)           AS products_held,
    GROUP_CONCAT(DISTINCT ca.card_product)    AS products_list,
    COUNT(DISTINCT ca.card_id)                AS total_cards,
    ROUND(SUM(t.amount), 2)                   AS total_spend,
    COUNT(DISTINCT t.category)                AS category_diversity,
    SUM(t.is_international)                   AS intl_txn_count,
    MAX(t.txn_date)                           AS last_txn_date,
    ROUND(
        julianday('now') - julianday(MAX(t.txn_date))
    , 0)                                      AS days_since_last_txn,

    -- ── Cross-sell flag logic ──────────────────────────────
    CASE
        -- Priority 1: High spender on single product → upsell
        WHEN COUNT(DISTINCT ca.card_product) = 1
         AND SUM(t.amount) > 500000              THEN 'High Potential - Upsell'

        -- Priority 2: Multi-category user with few products → bundle
        WHEN COUNT(DISTINCT t.category) >= 6
         AND COUNT(DISTINCT ca.card_product) < 3 THEN 'Multi-Category - Bundle'

        -- Priority 3: International transactions → Forex card
        WHEN SUM(t.is_international) > 5         THEN 'Forex Card Opportunity'

        -- Priority 4: No transaction in 60+ days → at risk
        WHEN julianday('now') - julianday(MAX(t.txn_date)) > 60
                                                  THEN 'At Risk - Re-engage'

        ELSE 'Monitor'
    END AS crosssell_flag,

    -- Revenue potential score (0–100)
    ROUND(
        CASE
            WHEN COUNT(DISTINCT ca.card_product) = 1
             AND SUM(t.amount) > 500000  THEN 85
            WHEN COUNT(DISTINCT t.category) >= 6
             AND COUNT(DISTINCT ca.card_product) < 3 THEN 70
            WHEN SUM(t.is_international) > 5 THEN 60
            WHEN julianday('now') - julianday(MAX(t.txn_date)) > 60 THEN 30
            ELSE 20
        END
    , 0) AS opportunity_score

FROM companies co
JOIN  cards ca        ON co.company_id = ca.company_id
LEFT JOIN transactions t ON ca.card_id = t.card_id AND t.is_declined = 0
GROUP BY co.company_id;


-- ────────────────────────────────────────────────────────────
-- VIEW 4: Card-level Utilisation
-- Purpose: Per-card engagement metrics
--          Used in: Engagement drop-off analysis
-- ────────────────────────────────────────────────────────────
CREATE VIEW IF NOT EXISTS vw_card_utilisation AS
SELECT
    ca.card_id,
    ca.company_id,
    ca.card_product,
    ca.credit_limit,
    ca.status,
    ca.cardholder_level,
    co.industry,
    co.geography,

    COUNT(t.txn_id)                           AS txn_count,
    ROUND(SUM(t.amount), 2)                   AS total_spend,
    ROUND(AVG(t.amount), 2)                   AS avg_txn_value,
    MAX(t.txn_date)                           AS last_txn_date,
    ROUND(
        julianday('now') - julianday(MAX(t.txn_date))
    , 0)                                      AS days_since_last_txn,
    ROUND(
        SUM(t.amount) / ca.credit_limit * 100, 2
    )                                         AS utilisation_pct,

    -- Engagement health bucket
    CASE
        WHEN julianday('now') - julianday(MAX(t.txn_date)) <= 7   THEN '0-7 days'
        WHEN julianday('now') - julianday(MAX(t.txn_date)) <= 14  THEN '8-14 days'
        WHEN julianday('now') - julianday(MAX(t.txn_date)) <= 30  THEN '15-30 days'
        WHEN julianday('now') - julianday(MAX(t.txn_date)) <= 60  THEN '31-60 days'
        WHEN julianday('now') - julianday(MAX(t.txn_date)) <= 90  THEN '61-90 days'
        ELSE '>90 days'
    END AS last_activity_bucket

FROM cards ca
JOIN companies co ON ca.company_id = co.company_id
LEFT JOIN transactions t ON ca.card_id = t.card_id AND t.is_declined = 0
GROUP BY ca.card_id;


-- ════════════════════════════════════════════════════════════
-- ANALYTICAL QUERIES
-- Ready-to-run queries for Tableau / ad-hoc analysis
-- ════════════════════════════════════════════════════════════

-- ── Q1: YoY Spend Growth by Industry ──────────────────────
SELECT
    industry,
    ROUND(SUM(CASE WHEN txn_month LIKE '2023%' THEN total_spend ELSE 0 END) / 10000000, 2) AS spend_2023_cr,
    ROUND(SUM(CASE WHEN txn_month LIKE '2024%' THEN total_spend ELSE 0 END) / 10000000, 2) AS spend_2024_cr,
    ROUND(
        (SUM(CASE WHEN txn_month LIKE '2024%' THEN total_spend ELSE 0 END) -
         SUM(CASE WHEN txn_month LIKE '2023%' THEN total_spend ELSE 0 END)) * 100.0 /
        NULLIF(SUM(CASE WHEN txn_month LIKE '2023%' THEN total_spend ELSE 0 END), 0),
    2) AS yoy_growth_pct
FROM vw_monthly_trend
GROUP BY industry
ORDER BY yoy_growth_pct DESC;


-- ── Q2: Top 10 Companies by Spend with Cross-sell Signal ──
SELECT
    cs.company_name,
    cs.industry,
    cs.geography,
    ROUND(cs.total_spend / 10000000, 2)  AS spend_cr,
    cs.products_held,
    cs.category_diversity,
    cs.days_since_last_txn,
    cs.crosssell_flag,
    cs.opportunity_score
FROM vw_crosssell_signals cs
ORDER BY cs.total_spend DESC
LIMIT 10;


-- ── Q3: Category Spend Share by Geography ─────────────────
SELECT
    geography,
    category,
    ROUND(total_spend / 10000000, 2)               AS spend_cr,
    ROUND(total_spend * 100.0 /
        SUM(total_spend) OVER (PARTITION BY geography),
    2)                                             AS pct_of_geo_spend
FROM vw_monthly_trend
GROUP BY geography, category
ORDER BY geography, spend_cr DESC;


-- ── Q4: Engagement Score per Company ──────────────────────
WITH base AS (
    SELECT
        ca.company_id,
        julianday('now') - julianday(MAX(t.txn_date))  AS days_since_last,
        COUNT(t.txn_id)                                 AS txn_count,
        COUNT(DISTINCT t.category)                      AS cat_diversity,
        AVG(t.is_international)                         AS intl_ratio
    FROM cards ca
    JOIN transactions t ON ca.card_id = t.card_id AND t.is_declined = 0
    GROUP BY ca.company_id
),
scored AS (
    SELECT
        company_id,
        ROUND(
            (MAX(0, 100 - days_since_last * 0.5)) * 0.30 +
            (MIN(100, txn_count * 2))              * 0.30 +
            (cat_diversity * 10)                   * 0.20 +
            (intl_ratio * 100)                     * 0.20
        , 1) AS engagement_score
    FROM base
)
SELECT
    s.company_id,
    co.company_name,
    co.industry,
    co.geography,
    s.engagement_score,
    CASE
        WHEN engagement_score >= 70 THEN 'High'
        WHEN engagement_score >= 40 THEN 'Medium'
        ELSE                            'Low'
    END AS engagement_tier,
    co.relationship_manager
FROM scored s
JOIN companies co ON s.company_id = co.company_id
ORDER BY engagement_score DESC;


-- ── Q5: Decline Rate Analysis ─────────────────────────────
SELECT
    co.industry,
    co.geography,
    ca.card_product,
    COUNT(t.txn_id)                                    AS total_txns,
    SUM(t.is_declined)                                 AS declined_txns,
    ROUND(SUM(t.is_declined) * 100.0 / COUNT(t.txn_id), 2) AS decline_rate_pct,
    ROUND(AVG(t.amount), 2)                            AS avg_txn_value
FROM transactions t
JOIN cards ca      ON t.card_id     = ca.card_id
JOIN companies co  ON ca.company_id = co.company_id
GROUP BY co.industry, co.geography, ca.card_product
HAVING total_txns > 10
ORDER BY decline_rate_pct DESC;