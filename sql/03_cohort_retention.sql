-- 03_cohort_retention.sql
-- Builds the monthly cohort retention table and a summary retention curve.
--
-- Logic:
--   1. cohort_base   : first purchase month for every customer
--   2. cohort_counts : distinct active customers per cohort and months-since-first
--                      (cohort_index counts calendar months, not 30-day windows)
--   3. retention     : active customers / cohort size
--
-- Two kinds of cells are flagged because they bias the averages:
--   * is_pre_existing_cohort : the cohort in the first month of the data. Every
--     customer who was already buying before the data starts lands here, so it
--     is full of established buyers and its retention is far higher than a
--     genuine new-customer cohort.
--   * is_partial_month : the activity month is the last month in the data and
--     the data stops before that month ends, so the cell is under-counted.
--
-- retention_curve averages each cohort_index across cohorts, weighted by
-- cohort size, using only unflagged cells.

DROP TABLE IF EXISTS cohort_retention CASCADE;
CREATE TABLE cohort_retention AS
WITH data_bounds AS (
    SELECT
        MIN(invoice_month)                                   AS first_month,
        MAX(invoice_month)                                   AS last_month,
        -- true when the data runs to the final day of its last month
        MAX(invoice_date)::DATE
            = (MAX(invoice_month) + INTERVAL '1 month' - INTERVAL '1 day')::DATE
                                                             AS last_month_complete
    FROM clean_retail
),

cohort_base AS (
    SELECT customer_id, MIN(invoice_month) AS cohort_month
    FROM clean_retail
    GROUP BY customer_id
),

cohort_counts AS (
    SELECT
        b.cohort_month,
        ((DATE_PART('year', c.invoice_month) - DATE_PART('year', b.cohort_month)) * 12
         + (DATE_PART('month', c.invoice_month) - DATE_PART('month', b.cohort_month)))::INT
                                                             AS cohort_index,
        c.invoice_month                                      AS activity_month,
        COUNT(DISTINCT c.customer_id)                        AS active_customers
    FROM clean_retail c
    JOIN cohort_base b ON c.customer_id = b.customer_id
    GROUP BY b.cohort_month, c.invoice_month
),

cohort_sizes AS (
    SELECT cohort_month, active_customers AS cohort_size
    FROM cohort_counts
    WHERE cohort_index = 0
)

SELECT
    cc.cohort_month,
    cc.cohort_index,
    cc.activity_month,
    cc.active_customers,
    cs.cohort_size,
    ROUND(cc.active_customers::NUMERIC / cs.cohort_size * 100, 2) AS retention_rate,
    (cc.cohort_month = db.first_month)                             AS is_pre_existing_cohort,
    (cc.activity_month = db.last_month AND NOT db.last_month_complete) AS is_partial_month
FROM cohort_counts cc
JOIN cohort_sizes cs ON cc.cohort_month = cs.cohort_month
CROSS JOIN data_bounds db
ORDER BY cc.cohort_month, cc.cohort_index;


DROP VIEW IF EXISTS retention_curve;
CREATE VIEW retention_curve AS
SELECT
    cohort_index,
    COUNT(*)                                                  AS cohorts,
    SUM(cohort_size)                                          AS customers_observed,
    SUM(active_customers)                                     AS active_customers,
    ROUND(SUM(active_customers)::NUMERIC / SUM(cohort_size) * 100, 2) AS retention_rate
FROM cohort_retention
WHERE NOT is_pre_existing_cohort
  AND NOT is_partial_month
GROUP BY cohort_index
ORDER BY cohort_index;

-- Preview
SELECT * FROM retention_curve WHERE cohort_index <= 12;
