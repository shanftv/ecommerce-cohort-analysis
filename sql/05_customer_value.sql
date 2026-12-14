-- 05_customer_value.sql
-- Historical value per customer: what each customer has spent so far.
--
-- This is NOT a lifetime-value forecast. (The earlier formula
-- AOV x orders-per-month x months simplifies to total revenue.)
-- The forward-looking CLV is built by scripts/clv_model.py, which fits
-- BG/NBD + Gamma-Gamma models and writes the clv_estimates table.

DROP TABLE IF EXISTS customer_value CASCADE;
CREATE TABLE customer_value AS
WITH customer_stats AS (
    SELECT
        customer_id,
        MIN(invoice_date)::DATE           AS first_purchase,
        MAX(invoice_date)::DATE           AS last_purchase,
        COUNT(DISTINCT invoice)           AS total_orders,
        ROUND(SUM(revenue)::NUMERIC, 2)   AS total_revenue
    FROM clean_retail
    GROUP BY customer_id
)
SELECT
    c.customer_id,
    c.first_purchase,
    c.last_purchase,
    (c.last_purchase - c.first_purchase)                      AS tenure_days,
    c.total_orders,
    c.total_revenue,
    ROUND(c.total_revenue / c.total_orders, 2)                AS avg_order_value,
    r.rfm_segment
FROM customer_stats c
LEFT JOIN rfm_segments r ON c.customer_id = r.customer_id
ORDER BY c.total_revenue DESC;
