import os
import pandas as pd
import psycopg2
from dotenv import load_dotenv

# Load database credentials
load_dotenv()

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

# Connect to Neon
conn = psycopg2.connect(POSTGRES_DSN)

try:
    with conn.cursor() as cur:

        # Check records for each stock
        cur.execute("""
            SELECT
                s.ticker,
                COUNT(sp.stock_price_id) AS total_records,
                MIN(sp.stock_date) AS first_date,
                MAX(sp.stock_date) AS last_date
            FROM raw.stocks s
            LEFT JOIN raw.stock_prices sp
                ON s.stock_id = sp.stock_id
            GROUP BY s.ticker
            ORDER BY s.ticker;
        """)

        df = pd.DataFrame(
            cur.fetchall(),
            columns=[
                "Ticker",
                "Total Records",
                "First Date",
                "Last Date"
            ]
        )

        print("\nSTOCK PRICE SUMMARY")
        print(df.to_string(index=False))

        # Check total records
        cur.execute("""
            SELECT COUNT(*)
            FROM raw.stock_prices;
        """)

        print("\nTotal records:", cur.fetchone()[0])

        # Check for duplicates
        cur.execute("""
            SELECT stock_id, stock_date, COUNT(*)
            FROM raw.stock_prices
            GROUP BY stock_id, stock_date
            HAVING COUNT(*) > 1;
        """)

        print("Duplicate groups:", len(cur.fetchall()))

        # Check for invalid prices
        cur.execute("""
            SELECT COUNT(*)
            FROM raw.stock_prices
            WHERE closing_price IS NULL
               OR closing_price <= 0;
        """)

        print("Invalid prices:", cur.fetchone()[0])

finally:
    conn.close()
