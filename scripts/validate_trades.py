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

        # Check total transactions
        cur.execute("""
            SELECT COUNT(*)
            FROM raw.trades;
        """)

        print("Total transactions:", cur.fetchone()[0])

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
            columns=["Ticker", "Total Trades"]
        )

        print("\nTRADE SUMMARY")
        print(df.to_string(index=False))

        # Check duplicate trade IDs
        cur.execute("""
            SELECT trade_id, COUNT(*)
            FROM raw.trades
            GROUP BY trade_id
            HAVING COUNT(*) > 1;
        """)

        print("\nDuplicate trade IDs:", len(cur.fetchall()))

        # Check unknown stock tickers
        cur.execute("""
            SELECT COUNT(*)
            FROM raw.trades t
            LEFT JOIN raw.stocks s
                ON t.ticker = s.ticker
            WHERE s.ticker IS NULL;
        """)

        print("Unknown tickers:", cur.fetchone()[0])

        # Check missing values
        cur.execute("""
            SELECT COUNT(*)
            FROM raw.trades
            WHERE NULLIF(TRIM(trade_id::text), '') IS NULL
               OR NULLIF(TRIM(trade_date::text), '') IS NULL
               OR NULLIF(TRIM(ticker::text), '') IS NULL
               OR NULLIF(TRIM(shares_bought::text), '') IS NULL
               OR NULLIF(TRIM(price_paid::text), '') IS NULL;
        """)

        print("Records with missing values:", cur.fetchone()[0])

        # Check invalid quantities and prices
        cur.execute("""
            SELECT COUNT(*)
            FROM raw.trades
            WHERE shares_bought::numeric <= 0
               OR price_paid::numeric <= 0;
        """)

        print("Invalid quantities or prices:", cur.fetchone()[0])

finally:
    conn.close()
