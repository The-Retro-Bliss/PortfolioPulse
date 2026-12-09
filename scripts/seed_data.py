import os
import pandas as pd
import psycopg2
from dotenv import load_dotenv
from pathlib import Path

# Load database credentials
load_dotenv()

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

# Locate project files
BASE_DIR = Path(__file__).resolve().parents[1]

SCHEMA_FILE = BASE_DIR / "sql" / "schema.sql"
CSV_FILE = BASE_DIR / "data" / "stocks.csv"

# Read the CSV file
df = pd.read_csv(CSV_FILE)

# Connect to Neon
conn = psycopg2.connect(POSTGRES_DSN)

try:
    with conn:
        with conn.cursor() as cur:

            # Create schema and tables
            with open(SCHEMA_FILE, "r", encoding="utf-8") as file:
                cur.execute(file.read())

            print("Schema and tables created successfully.")

            # Ingest stock reference data
            for row in df.itertuples(index=False):

                cur.execute("""
                    INSERT INTO raw.stocks (
                        stock_id,
                        stock_name,
                        ticker,
                        sector,
                        currency
                    )
                    VALUES (%s, %s, %s, %s, %s)

                    ON CONFLICT (stock_id)
                    DO UPDATE SET
                        stock_name = EXCLUDED.stock_name,
                        ticker = EXCLUDED.ticker,
                        sector = EXCLUDED.sector,
                        currency = EXCLUDED.currency;
                """, (
                    int(row.stock_id),
                    row.stock_name,
                    row.ticker,
                    row.sector,
                    row.currency
                ))

    print(f"Successfully processed {len(df)} stock records.")

finally:
    conn.close()
