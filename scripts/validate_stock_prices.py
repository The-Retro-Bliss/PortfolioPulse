import os
import pandas as pd
import psycopg2

from pathlib import Path
from dotenv import load_dotenv


# Load database credentials
ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

if not POSTGRES_DSN:
    raise ValueError("POSTGRES_DSN is missing")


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

        total_records = cur.fetchone()[0]

        print("\nTotal records:", total_records)


        # Define data quality checks
        checks = {

            "Stocks without price records": """
                SELECT COUNT(*)
                FROM raw.stocks s
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM raw.stock_prices sp
                    WHERE sp.stock_id = s.stock_id
                );
            """,

            "Duplicate stock price groups": """
                SELECT COUNT(*)
                FROM (
                    SELECT stock_id, stock_date
                    FROM raw.stock_prices
                    GROUP BY stock_id, stock_date
                    HAVING COUNT(*) > 1
                ) duplicates;
            """,

            "Invalid closing prices": """
                SELECT COUNT(*)
                FROM raw.stock_prices
                WHERE closing_price IS NULL
                   OR closing_price <= 0
                   OR closing_price::text IN (
                       'NaN',
                       'Infinity',
                       '-Infinity'
                   );
            """,

            "Unknown stock IDs": """
                SELECT COUNT(*)
                FROM raw.stock_prices sp
                LEFT JOIN raw.stocks s
                    ON sp.stock_id = s.stock_id
                WHERE s.stock_id IS NULL;
            """,

            "Invalid stock dates": """
                SELECT COUNT(*)
                FROM raw.stock_prices
                WHERE stock_date IS NULL
                   OR stock_date < DATE '2022-01-01'
                   OR stock_date >
                       (NOW() AT TIME ZONE
                       'America/New_York')::DATE;
            """
        }


        # Execute all validation checks
        issues = 0

        print("\nDATA QUALITY CHECKS")

        for name, query in checks.items():

            cur.execute(query)

            result = cur.fetchone()[0]

            print(f"{name}: {result}")

            issues += result


        # Determine final validation result
        if df.empty or total_records == 0 or issues > 0:

            raise ValueError(
                "Stock price validation failed."
            )

        print("\nStock price validation successful!")

finally:
    conn.close()