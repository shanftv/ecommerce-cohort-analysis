# E-Commerce Cohort & Retention Analysis

An end-to-end customer analytics project using PostgreSQL, Python, and Power BI.
Built on the UCI Online Retail II dataset (~1M transactions, 5,878 customers).

---

## What This Project Does

- Loads and cleans raw e-commerce transaction data into PostgreSQL
- Segments customers using **RFM scoring** (Recency, Frequency, Monetary)
- Calculates **Customer Lifetime Value (CLV)** per customer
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
│   ├── 02_clean.sql             # Filters to clean_retail (removes cancellations, nulls)
│   ├── 03_cohort_retention.sql  # Cohort retention query (display only)
│   ├── 04_rfm.sql               # RFM scoring → saves rfm_segments table
│   └── 05_clv.sql               # CLV estimation → saves clv_estimates table
├── scripts/
│   ├── load_data.py             # Loads CSV into PostgreSQL raw_retail table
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
psql -U postgres -d retail -f sql\04_rfm.sql
psql -U postgres -d retail -f sql\05_clv.sql
```

### 5. Export for dashboard
```powershell
.venv\Scripts\python.exe scripts\export_for_dashboard.py
```

Then open `dashboard/ecommerce-cohort-dashboard.pbix` in Power BI Desktop.

---

## Database Tables

| Table | Rows | Description |
|-------|------|-------------|
| `raw_retail` | 1,067,371 | Raw CSV data as loaded |
| `clean_retail` | 805,531 | Filtered: no cancellations, no null customer IDs, price > 0 |
| `rfm_segments` | 5,878 | RFM scores and segment labels per customer |
| `clv_estimates` | 5,878 | Lifetime value estimate per customer |

---

## RFM Segments

Customers are scored 1–5 on Recency, Frequency, and Monetary value using `NTILE(5)`.
Combined score (3–15) maps to four segments:

| Segment | Score | Count |
|---------|-------|-------|
| Champions | 13–15 | 1,296 |
| Loyal Customers | 10–12 | 1,360 |
| At Risk | 7–9 | 1,439 |
| Lost | 3–6 | 1,783 |

---

## Key Findings

- **Retention drops sharply after month 1** — only ~30–35% of customers return after their first purchase, making the 30-day window the highest-leverage point for win-back campaigns
- **Champions (22% of customers) drive disproportionate revenue** — average CLV is significantly higher than Lost customers
- **Wholesale buyers skew monetary scores** — customers like ID 13694 (143 orders, £196k spend) are outliers worth treating separately

---

## Dataset

UCI Online Retail II — transactions from a UK-based online retailer, 2009–2011.
Available on Kaggle: search "UCI Online Retail II".
