DROP TABLE IF EXISTS clean_retail CASCADE;
CREATE TABLE clean_retail AS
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
FROM raw_retail
WHERE
    customer_id IS NOT NULL          -- remove guest checkouts (~243k rows)
    AND invoice NOT LIKE 'C%'        -- remove cancellations (invoices starting with C)
    AND quantity > 0                 -- remove negative adjustments
    AND price > 0;                   -- remove zero-price/test rows
