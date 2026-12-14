# E-Commerce Cohort, RFM & Lifetime Value Analysis

Customer analytics on two years of transactions from a UK online retailer (about 1M rows and
5,852 customers after cleaning). The project answers three questions: do new customers come back,
which customers drive the value, and what are they likely to be worth next year?

**Tools:** PostgreSQL · Python (pandas, lifetimes, matplotlib) · Power BI

---

## Key findings

![Cohort retention heatmap](images/cohort_heatmap.png)

**1. About 80% of new customers don't come back the month after their first purchase.**
Month-1 retention averages 21.0% across new-customer cohorts (9–32% by cohort). Converting
first-time buyers into a second purchase is the biggest lever.

**2. After that first drop, a stable core of about a fifth keeps buying.** Retention holds at 18–22% through
month 7, eases to 13–15% by months 9–11, then rises back to 18% at month 12, when the next
pre-Christmas buying season starts.

![Retention curve](images/retention_curve.png)

**3. The first month of data is not a real cohort.** Everyone who was already a customer when the
data starts (Dec 2009) shows up as "new" that month, so the cohort retains far better (35% in
month 1, 50% in month 11). A naive analysis reports 30–35% retention because of it. It is flagged
and excluded from the averages.

**4. Champions are 21% of customers but 71% of revenue to date and 67% of predicted revenue
over the next 12 months.** Lost customers are 32% of the base but under 6% of future value.

![Segment value](images/segment_value.png)

**5. A handful of wholesale buyers dominate spend.** The top three customers have spent
£300k–£581k each. They are worth managing as accounts rather than through marketing campaigns.

### What I'd recommend

- **Focus retention spend on the first 30–60 days.** A second-purchase offer or onboarding
  sequence targets the point where 4 out of 5 customers are lost.
- **Protect Champions.** Two-thirds of next year's predicted revenue comes from 1,250 customers;
  an account-style programme for them costs little relative to that value.
- **Plan for the seasonal peak.** Reactivation campaigns timed for September–October ride the
  pre-Christmas lift visible at month 12.
- **Don't spend heavily on the Lost segment.** It holds a third of customers but little future value.

---

## Approach

| Step | What it does | File |
|------|--------------|------|
| Load | Loads the raw CSV or UCI Excel workbook into PostgreSQL | `scripts/load_data.py` |
| Clean | Removes duplicates, cancellations, guest checkouts, fees and test rows | `sql/02_clean.sql` |
| Cohorts | Monthly cohort retention, with data-quality flags and a weighted retention curve | `sql/03_cohort_retention.sql` |
| RFM | Scores Recency, Frequency and Monetary value 1–5 and assigns four segments | `sql/04_rfm.sql` |
| Value to date | Historical spend, orders and average order value per customer | `sql/05_customer_value.sql` |
| CLV | Predicts 12-month value with BG/NBD and Gamma-Gamma models | `scripts/clv_model.py` |
| Outputs | CSVs for Power BI and the charts above | `scripts/export_for_dashboard.py`, `scripts/make_charts.py` |

### Data quality decisions

| Issue | Rows affected | Decision |
|-------|---------------|----------|
| Exact duplicate rows | 34,335 | Removed |
| Guest checkouts (no customer ID) | ~243k | Removed: can't be tracked over time |
| Cancellations and negative quantities | — | Removed |
| Postage, bank charges, Amazon fees, manual adjustments, vouchers | — | Removed: only stock codes starting with 5 digits count as products |
| First month of data contains all pre-existing customers | 1 cohort | Kept, but flagged and excluded from averages |
| Data ends on 9 Dec 2011, partway through the month | Final month | Flagged and excluded from averages |

The result is 776,577 clean rows from 1,067,371 raw rows.

### RFM segments

Each customer is scored 1–5 on Recency, Frequency and Monetary value by percentile rank.
Customers with identical values always get the same score. This matters because 28% of
customers have exactly one order, and `NTILE` would split them across scores arbitrarily.

| Segment | RFM score | Customers | Avg. spend to date | Share of revenue to date | Share of predicted 12-month revenue |
|---------|-----------|-----------|--------------------|--------------------------|-------------------------------------|
| Champions | 13–15 | 1,250 | £9,760 | 71.5% | 67.1% |
| Loyal Customers | 10–12 | 1,315 | £2,329 | 17.9% | 18.4% |
| At Risk | 7–9 | 1,409 | £874 | 7.2% | 8.9% |
| Lost | 3–6 | 1,878 | £306 | 3.4% | 5.6% |

### Customer lifetime value

`scripts/clv_model.py` fits two standard probabilistic models from the `lifetimes` package:

- **BG/NBD** predicts how many purchases each customer will make and the probability they are still active.
- **Gamma-Gamma** predicts how much they spend per order. One-time buyers get the population average.

`predicted_clv_12m` is the expected revenue over the next 12 months, discounted at 1% a month.

**Validation.** Fitted on all but the last 6 months, the model predicted 7,692 repeat purchases
in the holdout period against 7,735 actual, with a per-customer correlation of 0.85. Total
predicted revenue for the next 12 months is £8.41M, in line with the £8.23M customers spent in
the last 12 months of data.

**Limitations.**
- BG/NBD gives every one-time buyer (1,673 customers) a 100% chance of still being active,
  because it has no repeat purchases to judge them by. `prob_alive` is only meaningful for repeat buyers.
- The Gamma-Gamma model is fitted without regularisation. On this data even a small penalty makes
  the fit invalid (q ≤ 1) and predictions go negative, so the script stops with an error if that happens.
- Values are revenue, not profit: the dataset has no cost data.

---

## Run it yourself

### Requirements
- Python 3.10+
- PostgreSQL 16
- Power BI Desktop (optional, Windows only), for the dashboard

### 1. Get the data
Download [Online Retail II from the UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
and put `online_retail_II.xlsx` (or the Kaggle `online_retail_II.csv`) in a `data/` folder.

### 2. Install and configure
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
```
Then put your PostgreSQL password in `.env`.

### 3. Run the pipeline
```bash
psql -U postgres -c "CREATE DATABASE retail;"
python scripts/load_data.py

psql -U postgres -d retail -f sql/02_clean.sql
psql -U postgres -d retail -f sql/03_cohort_retention.sql
psql -U postgres -d retail -f sql/04_rfm.sql
psql -U postgres -d retail -f sql/05_customer_value.sql

python scripts/clv_model.py --validate   # optional: holdout check
python scripts/clv_model.py

python scripts/export_for_dashboard.py
python scripts/make_charts.py
```

The exported CSVs are in `dashboard/`. Open `dashboard/ecommerce-cohort-dashboard.pbix` in
Power BI Desktop and refresh to load them.

---

## Project structure

```
ecommerce-cohort-analysis/
├── data/                         # Raw dataset (git-ignored; see "Get the data")
├── sql/
│   ├── 01_schema.sql             # raw_retail table definition
│   ├── 02_clean.sql              # clean_retail
│   ├── 03_cohort_retention.sql   # cohort_retention table + retention_curve view
│   ├── 04_rfm.sql                # rfm_segments
│   └── 05_customer_value.sql     # customer_value (historical spend)
├── scripts/
│   ├── load_data.py              # CSV / Excel → PostgreSQL
│   ├── clv_model.py              # clv_estimates (predicted 12-month CLV)
│   ├── export_for_dashboard.py   # tables → dashboard/*.csv
│   └── make_charts.py            # dashboard/*.csv → images/*.png
├── dashboard/
│   ├── cohort_retention.csv
│   ├── retention_curve.csv
│   ├── rfm_segments.csv
│   ├── customer_value.csv
│   ├── clv_estimates.csv
│   └── ecommerce-cohort-dashboard.pbix
├── images/                       # Charts used in this README
├── .env.example                  # Database settings template
└── requirements.txt
```

---

## Dataset

Online Retail II, by Daqing Chen, from the
[UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii).
All transactions of a UK-based online retailer of giftware from 1 Dec 2009 to 9 Dec 2011.
Many of its customers are wholesalers.
