import os
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
CSV_PATH = os.path.join(DATA_DIR, "online_retail_II.csv")
XLSX_PATH = os.path.join(DATA_DIR, "online_retail_II.xlsx")


def load_raw_data(engine):
    # Accepts the Kaggle CSV or the original UCI workbook (two yearly sheets)
    if os.path.exists(CSV_PATH):
        print("Reading CSV...")
        df = pd.read_csv(
            CSV_PATH,
            dtype={"Customer ID": str},   # keep as string, avoids 13085.0 float issue
            parse_dates=["InvoiceDate"],
        )
    elif os.path.exists(XLSX_PATH):
        print("Reading Excel workbook (takes a few minutes)...")
        sheets = pd.read_excel(
            XLSX_PATH, sheet_name=None,
            dtype={"Customer ID": str, "Invoice": str, "StockCode": str},
        )
        df = pd.concat(sheets.values(), ignore_index=True)
    else:
        raise FileNotFoundError(
            f"Put online_retail_II.csv or online_retail_II.xlsx in {os.path.abspath(DATA_DIR)}"
        )

    # Rename columns to match the SQL table
    df.columns = [
        "invoice", "stock_code", "description",
        "quantity", "invoice_date", "price",
        "customer_id", "country",
    ]

    print(f"Loaded {len(df):,} rows.")

    # Drop and reload raw table so this script is safe to re-run
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS raw_retail CASCADE"))
    print("Dropped existing raw_retail table (if any).")

    print("Writing to PostgreSQL — this may take a minute...")
    df.to_sql(
        name="raw_retail",
        con=engine,
        if_exists="replace",
        index=False,
        chunksize=10_000,
        method="multi",
    )
    print(f"Done. {len(df):,} rows written to raw_retail.")


def main():
    connection_url = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    engine = create_engine(connection_url)

    load_raw_data(engine)

    print("\nNext steps: run the SQL files in order:")
    print("  02_clean.sql            → creates clean_retail")
    print("  03_cohort_retention.sql → cohort_retention table + retention_curve view")
    print("  04_rfm.sql              → rfm_segments")
    print("  05_customer_value.sql   → customer_value (historical spend)")
    print("then: scripts/clv_model.py → clv_estimates (predicted 12-month CLV)")


if __name__ == "__main__":
    main()
