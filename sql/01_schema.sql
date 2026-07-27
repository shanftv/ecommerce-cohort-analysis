CREATE TABLE IF NOT EXISTS raw_retail (
    invoice       TEXT,
    stock_code    TEXT,
    description   TEXT,
    quantity      INTEGER,
    invoice_date  TIMESTAMP,
    price         NUMERIC(10, 2),
    customer_id   TEXT,
    country       TEXT
);
