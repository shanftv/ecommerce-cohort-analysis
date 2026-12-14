-- 02_clean.sql
-- Builds clean_retail from raw_retail.
--
-- Rules:
--   * drop exact duplicate rows (the published CSV contains tens of thousands)
--   * drop guest checkouts (no customer_id)
--   * drop cancellations (invoice starts with 'C') and negative adjustments
--   * drop zero-price / test rows
--   * keep only real products: stock codes that start with 5 digits
--     (e.g. 85123A, 22423). This removes POST, DOT, M, C2, BANK CHARGES,
--     AMAZONFEE, ADJUST, TEST001, gift vouchers, etc., which are fees or
--     manual adjustments rather than purchases.

DROP TABLE IF EXISTS clean_retail CASCADE;
CREATE TABLE clean_retail AS
WITH deduped AS (
    SELECT DISTINCT
        invoice,
        stock_code,
        description,
        quantity,
        invoice_date,
        price,
        customer_id,
        country
    FROM raw_retail
)
SELECT
    invoice,
    stock_code,
    description,
    quantity,
    invoice_date,
    price,
    customer_id,
    country,
    ROUND((quantity * price)::NUMERIC, 2) AS revenue,
    DATE_TRUNC('month', invoice_date)::DATE AS invoice_month
FROM deduped
WHERE
    customer_id IS NOT NULL
    AND invoice NOT LIKE 'C%'
    AND quantity > 0
    AND price > 0
    AND stock_code ~ '^[0-9]{5}';
