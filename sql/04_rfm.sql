-- 04_rfm.sql
-- RFM segmentation: scores each customer 1-5 on Recency, Frequency, Monetary.
--
-- Recency  : days since last purchase (lower = better, so score is inverted)
-- Frequency: number of distinct invoices
-- Monetary : total revenue spent
--
-- Scores are assigned using NTILE(5) — splits customers into 5 equal buckets.
-- Score 5 = best, Score 1 = worst.
-- Final rfm_score = R + F + M (range 3–15).

-- CREATE TABLE must come before the WITH clause in PostgreSQL
DROP TABLE IF EXISTS rfm_segments CASCADE;
CREATE TABLE rfm_segments AS
WITH reference_date AS (
    -- Use the day after the last transaction as "today"
    SELECT MAX(invoice_date)::DATE + 1 AS today FROM clean_retail
),

rfm_base AS (
    SELECT
        customer_id,
        MAX(invoice_date::DATE)                          AS last_purchase_date,
        COUNT(DISTINCT invoice)                          AS frequency,
        ROUND(SUM(revenue)::NUMERIC, 2)                 AS monetary
    FROM clean_retail
    GROUP BY customer_id
),

rfm_values AS (
    SELECT
        r.customer_id,
        (rd.today - r.last_purchase_date)               AS recency_days,
        r.frequency,
        r.monetary
    FROM rfm_base r
    CROSS JOIN reference_date rd
),

rfm_scores AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        -- Recency: fewer days = better, so invert the NTILE order
        NTILE(5) OVER (ORDER BY recency_days DESC)      AS r_score,
        NTILE(5) OVER (ORDER BY frequency ASC)          AS f_score,
        NTILE(5) OVER (ORDER BY monetary ASC)           AS m_score
    FROM rfm_values
)

SELECT
    customer_id,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    (r_score + f_score + m_score)                       AS rfm_score,
    CASE
        WHEN (r_score + f_score + m_score) >= 13 THEN 'Champions'
        WHEN (r_score + f_score + m_score) >= 10 THEN 'Loyal Customers'
        WHEN (r_score + f_score + m_score) >= 7  THEN 'At Risk'
        ELSE                                           'Lost'
    END                                                 AS rfm_segment
FROM rfm_scores
ORDER BY rfm_score DESC;
