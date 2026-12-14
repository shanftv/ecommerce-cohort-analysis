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

# All tables are built by the SQL files and scripts/clv_model.py
exports = {
    "rfm_segments.csv": "SELECT * FROM rfm_segments",
    "customer_value.csv": "SELECT * FROM customer_value",
    "clv_estimates.csv": "SELECT * FROM clv_estimates",
    "cohort_retention.csv": "SELECT * FROM cohort_retention ORDER BY cohort_month, cohort_index",
    "retention_curve.csv": "SELECT * FROM retention_curve",
}

for filename, query in exports.items():
    df = pd.read_sql(query, engine)
    path = os.path.join(DASHBOARD, filename)
    df.to_csv(path, index=False)
    print(f"Exported {len(df):,} rows -> dashboard/{filename}")

print("\nDone. Load the CSV files from the dashboard/ folder into Power BI.")
