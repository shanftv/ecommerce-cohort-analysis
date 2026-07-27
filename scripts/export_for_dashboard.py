import os
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()

engine = create_engine(
    f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)

DASHBOARD = os.path.join(os.path.dirname(__file__), "..", "dashboard")

exports = {
    "rfm_segments.csv": "SELECT * FROM rfm_segments",
    "clv_estimates.csv": "SELECT * FROM clv_estimates",
    "cohort_retention.csv": """
        WITH cohort_base AS (
            SELECT customer_id, MIN(invoice_month) AS cohort_month
            FROM clean_retail GROUP BY customer_id
        ),
        cohort_counts AS (
            SELECT
                b.cohort_month,
                (DATE_PART('year', c.invoice_month) - DATE_PART('year', b.cohort_month)) * 12
                + (DATE_PART('month', c.invoice_month) - DATE_PART('month', b.cohort_month)) AS cohort_index,
                COUNT(DISTINCT c.customer_id) AS active_customers
            FROM clean_retail c
            JOIN cohort_base b ON c.customer_id = b.customer_id
            GROUP BY b.cohort_month, cohort_index
        ),
        cohort_sizes AS (
            SELECT cohort_month, active_customers AS cohort_size
            FROM cohort_counts WHERE cohort_index = 0
        )
        SELECT
            cc.cohort_month,
            cc.cohort_index,
            cc.active_customers,
            cs.cohort_size,
            ROUND(cc.active_customers::NUMERIC / cs.cohort_size * 100, 2) AS retention_rate
        FROM cohort_counts cc
        JOIN cohort_sizes cs ON cc.cohort_month = cs.cohort_month
        ORDER BY cc.cohort_month, cc.cohort_index
    """,
}

for filename, query in exports.items():
    df = pd.read_sql(query, engine)
    path = os.path.join(DASHBOARD, filename)
    df.to_csv(path, index=False)
    print(f"Exported {len(df):,} rows -> dashboard/{filename}")

print("\nDone. Load the CSV files from the dashboard/ folder into Power BI.")
