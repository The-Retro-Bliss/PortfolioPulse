import os
import math
import yfinance as yf
import psycopg2

from datetime import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from psycopg2.extras import execute_values


# Configure yfinance error handling

yf.config.debug.hide_exceptions = False


# Load database credentials

load_dotenv()

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

if not POSTGRES_DSN:
    raise ValueError("POSTGRES_DSN is missing")


# Set historical date range

START_DATE = "2022-01-01"

END_DATE = datetime.now(
    ZoneInfo("America/New_York")
).date().isoformat()


# Connect to Neon

conn = psycopg2.connect(POSTGRES_DSN)


try:

    # Retrieve stocks from Neon

    with conn.cursor() as cur:

        cur.execute("""
            SELECT stock_id, ticker
            FROM raw.stocks
            ORDER BY stock_id;
        """)

        stocks = cur.fetchall()

    if not stocks:
        raise ValueError("No stocks found in raw.stocks")

    print(f"Found {len(stocks)} stocks.")

    all_records = []


    # Retrieve historical prices for each stock

    for stock_id, ticker in stocks:

        print(f"Fetching data for {ticker}...")

        stock = yf.Ticker(ticker)

        df = stock.history(
            start=START_DATE,
            end=END_DATE,
            interval="1d",
            auto_adjust=False
        )


        # Check whether data was returned

        if df.empty:
            raise ValueError(f"No data returned for {ticker}")


        # Extract the required fields

        records = []

        for stock_date, row in df.iterrows():

            closing_price = float(row["Close"])

            if not math.isfinite(closing_price) or closing_price <= 0:
                raise ValueError(
                    f"Invalid closing price for {ticker} on {stock_date}"
                )

            records.append((
                stock_id,
                stock_date.date(),
                round(closing_price, 6)
            ))

        all_records.extend(records)

        print(f"{ticker}: {len(records)} records retrieved.")


    # Insert or update records in Neon

    with conn:

        with conn.cursor() as cur:

            execute_values(cur, """
                INSERT INTO raw.stock_prices (
                    stock_id,
                    stock_date,
                    closing_price
                )
                VALUES %s

                ON CONFLICT (stock_id, stock_date)

                DO UPDATE SET
                    closing_price = EXCLUDED.closing_price,
                    fetched_at = NOW();
            """, all_records, page_size=1000)


    # Display ingestion summary

    print("--------------------------------")
    print("Stock price ingestion successful!")
    print(f"Total records processed: {len(all_records)}")


finally:

    # Close database connection

    conn.close()
