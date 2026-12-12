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

        # Check total transactions
        cur.execute("""
            SELECT COUNT(*)
            FROM raw.trades;
        """)

        total_records = cur.fetchone()[0]

        print("Total transactions:", total_records)


        # Check transactions per stock
        cur.execute("""
            SELECT
                ticker,
                COUNT(*) AS total_trades
            FROM raw.trades
            GROUP BY ticker
            ORDER BY ticker;
        """)

        df = pd.DataFrame(
            cur.fetchall(),
            columns=[
                "Ticker",
                "Total Trades"
            ]
        )

        print("\nTRADE SUMMARY")
        print(df.to_string(index=False))


        # Define data quality checks
        checks = {

            "Duplicate trade IDs": """
                SELECT COUNT(*)
                FROM (
                    SELECT TRIM(trade_id)
                    FROM raw.trades
                    GROUP BY TRIM(trade_id)
                    HAVING COUNT(*) > 1
                ) duplicates;
            """,

            "Unknown stock tickers": """
                SELECT COUNT(*)
                FROM raw.trades t
                LEFT JOIN raw.stocks s
                    ON UPPER(TRIM(t.ticker)) = s.ticker
                WHERE s.stock_id IS NULL;
            """,

            "Records with missing values": """
                SELECT COUNT(*)
                FROM raw.trades
                WHERE NULLIF(TRIM(trade_id), '') IS NULL
                   OR NULLIF(TRIM(trade_date), '') IS NULL
                   OR NULLIF(TRIM(ticker), '') IS NULL
                   OR NULLIF(TRIM(shares_bought), '') IS NULL
                   OR NULLIF(TRIM(price_paid), '') IS NULL;
            """,

            "Invalid quantities or prices": """
                SELECT COUNT(*)
                FROM raw.trades
                WHERE shares_bought::NUMERIC <= 0
                   OR price_paid::NUMERIC <= 0
                   OR shares_bought::NUMERIC::TEXT IN (
                       'NaN', 'Infinity', '-Infinity'
                   )
                   OR price_paid::NUMERIC::TEXT IN (
                       'NaN', 'Infinity', '-Infinity'
                   );
            """,

            "Invalid trade dates": """
                SELECT COUNT(*)
                FROM raw.trades
                WHERE trade_date::DATE < DATE '2022-01-01'
                   OR trade_date::DATE >
                       (NOW() AT TIME ZONE
                       'America/New_York')::DATE;
            """,

            "Trades without corresponding stock prices": """
                SELECT COUNT(*)
                FROM raw.trades t
                LEFT JOIN raw.stocks s
                    ON UPPER(TRIM(t.ticker)) = s.ticker
                LEFT JOIN raw.stock_prices sp
                    ON s.stock_id = sp.stock_id
                    AND t.trade_date::DATE = sp.stock_date
                WHERE sp.stock_price_id IS NULL;
            """
        }


        # Execute data quality checks
        issues = 0

        print("\nDATA QUALITY CHECKS")

        for name, query in checks.items():

            cur.execute(query)

            result = cur.fetchone()[0]

            print(f"{name}: {result}")

            issues += result


        # Determine final validation result
        if total_records == 0 or issues > 0:

            raise ValueError(
                "Trade validation failed."
            )

        print("\nTrade validation successful!")

finally:
    conn.close()