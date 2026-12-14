# E-Commerce Cohort & Retention Analysis

An end-to-end customer analytics project using PostgreSQL, Python, and Power BI.
Built on the UCI Online Retail II dataset (~1M transactions, 5,878 customers).

---

## What This Project Does

- Loads and cleans raw e-commerce transaction data into PostgreSQL
- Segments customers using **RFM scoring** (Recency, Frequency, Monetary)
- Predicts **12-month Customer Lifetime Value (CLV)** per customer with BG/NBD + Gamma-Gamma models
- Builds a **monthly cohort retention table** to track how customers return over time
- Visualises all three analyses in a **Power BI dashboard**

---

## Project Structure

```
ecommerce-cohort-analysis/
├── data/                        # Raw dataset (git-ignored)
│   └── online_retail_II.csv
├── sql/
│   ├── 01_schema.sql            # Creates raw_retail table
│   ├── 02_clean.sql             # clean_retail: dedupes, removes cancellations, nulls, fees
│   ├── 03_cohort_retention.sql  # cohort_retention table + retention_curve view
│   ├── 04_rfm.sql               # RFM scoring → saves rfm_segments table
│   └── 05_customer_value.sql    # Historical spend per customer → customer_value table
├── scripts/
│   ├── load_data.py             # Loads CSV into PostgreSQL raw_retail table
│   ├── clv_model.py             # Predicted 12-month CLV → clv_estimates table
│   └── export_for_dashboard.py  # Exports tables to CSV for Power BI
├── dashboard/
│   ├── cohort_retention.csv     # Exported cohort data for Power BI
│   └── ecommerce-cohort-dashboard.pbix
├── .env                         # DB credentials (git-ignored)
├── .gitignore
└── requirements.txt
```

---

## Setup

### Requirements
- Python 3.10+
- PostgreSQL 16
- Power BI Desktop

### 1. Clone and install dependencies
```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Configure credentials
Copy `.env` and fill in your details:
```
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=retail
DB_USER=postgres
DB_PASSWORD=your_password
```

### 3. Create the database
```powershell
psql -U postgres -c "CREATE DATABASE retail;"
```

### 4. Run the pipeline
```powershell
# Load raw data
.venv\Scripts\python.exe scripts\load_data.py

# Build all tables (run in order)
psql -U postgres -d retail -f sql\01_schema.sql
psql -U postgres -d retail -f sql\02_clean.sql
psql -U postgres -d retail -f sql\03_cohort_retention.sql
psql -U postgres -d retail -f sql\04_rfm.sql
psql -U postgres -d retail -f sql\05_customer_value.sql

# Optional: check the CLV model on a 6-month holdout first
.venv\Scripts\python.exe scripts\clv_model.py --validate

# Predicted CLV (needs rfm_segments)
.venv\Scripts\python.exe scripts\clv_model.py
```

### 5. Export for dashboard
```powershell
.venv\Scripts\python.exe scripts\export_for_dashboard.py
```

Then open `dashboard/ecommerce-cohort-dashboard.pbix` in Power BI Desktop.

---

## Database Tables

| Table | Description |
|-------|-------------|
| `raw_retail` | Raw CSV data as loaded (1,067,371 rows) |
| `clean_retail` | Exact duplicates removed; no cancellations, no null customer IDs, price and quantity > 0; real products only (stock codes starting with 5 digits, so postage, fees, adjustments and vouchers are excluded) |
| `cohort_retention` | Retention per cohort month and months-since-first-purchase, with `is_pre_existing_cohort` and `is_partial_month` flags |
| `retention_curve` (view) | Size-weighted average retention by month, excluding flagged cells |
| `rfm_segments` | RFM scores and segment labels per customer (about 5,880) |
| `customer_value` | Historical spend, order count, average order value and tenure per customer |
| `clv_estimates` | Predicted purchases, probability still active, and predicted 12-month CLV per customer |

---

## RFM Segments

Customers are scored 1–5 on Recency, Frequency, and Monetary value by percentile rank
(bands of 20%). Customers with identical values always get the same score: this matters
for Frequency, where a large share of customers have exactly one order. Combined score
(3–15) maps to four segments:

| Segment | Score |
|---------|-------|
| Champions | 13–15 |
| Loyal Customers | 10–12 |
| At Risk | 7–9 |
| Lost | 3–6 |

Segment sizes are printed by `export_for_dashboard.py` and shown in the dashboard.

---

## Customer Lifetime Value

`scripts/clv_model.py` fits two standard models from the `lifetimes` package on order-level data:

- **BG/NBD**: how often each customer buys and the probability they are still active
- **Gamma-Gamma**: how much they spend per order (one-time buyers get the population average)

`predicted_clv_12m` is the expected revenue over the next 12 months, discounted at 1% a month.
Run `--validate` to fit on all but the last 6 months and compare predicted and actual purchases.

`customer_value.total_revenue` is what each customer has spent so far. It is historical, not a forecast.

---

## Key Findings

Retention figures are size-weighted averages across cohorts. They exclude the first cohort
(Dec 2009) and the incomplete final month (data ends 9 Dec 2011).

- **About 80% of new customers don't come back the month after their first purchase.**
  Month-1 retention averages 20.8% (range 9–32% by cohort). Converting first-time buyers into a
  second purchase is the biggest lever.
- **The customers who do return stay steady.** Retention holds around 18–21% through month 7,
  falls to about 13–15% by months 9–11, then rises back to 18% at month 12, when the annual
  pre-Christmas buying season comes round again.
- **The Dec 2009 cohort is not a real cohort of new customers.** It contains everyone who was
  already buying when the data starts, so it retains far better (35% at month 1, about 50% at
  month 11). It is flagged and excluded from the averages.
- **Wholesale buyers skew monetary scores.** Customers like ID 13694 (143 orders, £196k spend) are
  outliers worth treating separately.

---

## Dataset

UCI Online Retail II — transactions from a UK-based online retailer, 2009–2011.
Available on Kaggle: search "UCI Online Retail II".
