-- 03_cohort_retention.sql
-- Builds a monthly cohort retention table.
--
-- Logic:
--   1. cohort_base   : find the first purchase month for every customer
--   2. cohort_detail : for each transaction, calculate how many months after
--                      the customer's first purchase it occurred (cohort_index)
--   3. retention     : count distinct active customers per cohort + index,
--                      then divide by cohort size to get retention rate

-- Step 1: first purchase month per customer
WITH cohort_base AS (
    SELECT
        customer_id,
        MIN(invoice_month) AS cohort_month
    FROM clean_retail
    GROUP BY customer_id
),

-- Step 2: tag every transaction with its cohort and how many months later it is
cohort_detail AS (
    SELECT
        c.customer_id,
        b.cohort_month,
        c.invoice_month,
        (DATE_PART('year', c.invoice_month) - DATE_PART('year', b.cohort_month)) * 12
        + (DATE_PART('month', c.invoice_month) - DATE_PART('month', b.cohort_month))
        AS cohort_index
    FROM clean_retail c
    JOIN cohort_base b ON c.customer_id = b.customer_id
),

-- Step 3: count active customers per cohort per month
cohort_counts AS (
    SELECT
        cohort_month,
        cohort_index,
        COUNT(DISTINCT customer_id) AS active_customers
    FROM cohort_detail
    GROUP BY cohort_month, cohort_index
),

-- Step 4: get cohort size (index = 0 is the starting month)
cohort_sizes AS (
    SELECT
        cohort_month,
        active_customers AS cohort_size
    FROM cohort_counts
    WHERE cohort_index = 0
)

-- Final: retention rate per cohort per month
SELECT
    cc.cohort_month,
    cc.cohort_index,
    cc.active_customers,
    cs.cohort_size,
    ROUND(cc.active_customers::NUMERIC / cs.cohort_size * 100, 2) AS retention_rate
FROM cohort_counts cc
JOIN cohort_sizes cs ON cc.cohort_month = cs.cohort_month
ORDER BY cc.cohort_month, cc.cohort_index;
