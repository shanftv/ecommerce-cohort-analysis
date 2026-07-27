-- 05_clv.sql
-- Customer Lifetime Value (CLV) estimation per customer.
--
-- Formula:
--   CLV = Average Order Value x Purchase Frequency x Customer Lifespan (months)
--
-- Where:
--   Average Order Value  = total revenue / number of orders
--   Purchase Frequency   = number of orders / active months
--   Customer Lifespan    = months between first and last purchase (min 1)

DROP TABLE IF EXISTS clv_estimates CASCADE;
CREATE TABLE clv_estimates AS
WITH customer_stats AS (
    SELECT
        customer_id,
        MIN(invoice_date)::DATE                                      AS first_purchase,
        MAX(invoice_date)::DATE                                      AS last_purchase,
        COUNT(DISTINCT invoice)                                      AS total_orders,
        ROUND(SUM(revenue)::NUMERIC, 2)                             AS total_revenue,
        -- active months: at least 1 to avoid division by zero
        GREATEST(
            (DATE_PART('year', MAX(invoice_date)) - DATE_PART('year', MIN(invoice_date))) * 12
            + (DATE_PART('month', MAX(invoice_date)) - DATE_PART('month', MIN(invoice_date))),
            1
        )                                                            AS active_months
    FROM clean_retail
    GROUP BY customer_id
),

clv_calc AS (
    SELECT
        customer_id,
        first_purchase,
        last_purchase,
        total_orders,
        total_revenue,
        active_months,
        ROUND((total_revenue / total_orders)::NUMERIC, 2)           AS avg_order_value,
        ROUND((total_orders::NUMERIC / active_months::NUMERIC), 4)   AS purchase_frequency
    FROM customer_stats
)

SELECT
    c.customer_id,
    c.first_purchase,
    c.last_purchase,
    c.total_orders,
    c.total_revenue,
    c.active_months,
    c.avg_order_value,
    c.purchase_frequency,
    -- CLV = avg order value x purchase frequency x lifespan
    ROUND((c.avg_order_value * c.purchase_frequency * c.active_months)::NUMERIC, 2) AS clv,
    -- Join RFM segment for context
    r.rfm_segment
FROM clv_calc c
LEFT JOIN rfm_segments r ON c.customer_id = r.customer_id
ORDER BY clv DESC;
