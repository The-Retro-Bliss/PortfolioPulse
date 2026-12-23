import os
import math
import time
import yfinance as yf
import psycopg2

from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from psycopg2.extras import execute_values


# =========================================
# 1. Configure yfinance error handling
# =========================================

yf.config.debug.hide_exceptions = False

MAX_RETRIES = 3
RETRY_DELAY = 5


# =========================================
# 2. Load database credentials
# =========================================

ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

if not POSTGRES_DSN:
    raise ValueError("POSTGRES_DSN is missing")


# =========================================
# 3. Set historical date range
# =========================================

START_DATE = "2022-01-01"

END_DATE = datetime.now(
    ZoneInfo("America/New_York")
).date().isoformat()

expected_start = datetime.fromisoformat(
    START_DATE
).date()

requested_end = datetime.fromisoformat(
    END_DATE
).date()

print("STOCK PRICE INGESTION")
print("Start date:", START_DATE)
print("End date (exclusive):", END_DATE)


# =========================================
# 4. Connect to Neon
# =========================================

conn = psycopg2.connect(POSTGRES_DSN)

try:

    with conn.cursor() as cur:

        # Verify the target database
        cur.execute("SELECT current_database();")

        database = cur.fetchone()[0]

        if database != "portfoliopulse":
            raise ValueError(
                f"Unexpected database: {database}"
            )

        print(f"Connected to database: {database}")

        # Retrieve stocks from Neon
        cur.execute("""
            SELECT stock_id, ticker
            FROM raw.stocks
            ORDER BY stock_id;
        """)

        stocks = cur.fetchall()

    if not stocks:
        raise ValueError(
            "No stocks found in raw.stocks"
        )

    print(f"Found {len(stocks)} stocks.")

    all_records = []
    reference_dates = None
    total_skipped_rows = 0


    # =========================================
    # 5. Retrieve historical stock prices
    # =========================================

    for stock_id, ticker in stocks:

        print(f"\nFetching data for {ticker}...")

        stock = yf.Ticker(ticker)

        df = stock.history(
            start=START_DATE,
            end=END_DATE,
            interval="1d",
            auto_adjust=False
        )

        # Retry if the latest closing price is invalid
        for attempt in range(1, MAX_RETRIES + 1):

            if df.empty or "Close" not in df.columns:
                break

            latest_close = float(df["Close"].iloc[-1])

            if math.isfinite(latest_close) and latest_close > 0:
                break

            print(
                f"WARNING: Invalid latest closing price "
                f"for {ticker}. Retry {attempt}/{MAX_RETRIES}"
            )

            time.sleep(RETRY_DELAY)

            df = stock.history(
                start=START_DATE,
                end=END_DATE,
                interval="1d",
                auto_adjust=False
            )


        # =====================================
        # 6. Validate the Yahoo Finance response
        # =====================================

        if df.empty:
            raise ValueError(
                f"No data returned for {ticker}"
            )

        if "Close" not in df.columns:
            raise ValueError(
                f"Closing price column missing for {ticker}"
            )

        trading_dates = {
            d.date() for d in df.index
        }

        # Check for duplicate trading dates
        if len(trading_dates) != len(df):
            raise ValueError(
                f"Duplicate trading dates for {ticker}"
            )

        first_date = min(trading_dates)
        latest_date = max(trading_dates)

        # Check historical coverage
        if first_date > expected_start + timedelta(days=7):
            raise ValueError(
                f"Incomplete historical data for {ticker}"
            )

        # Check data freshness
        if (requested_end - latest_date).days > 5:
            raise ValueError(
                f"Outdated stock prices for {ticker}: "
                f"{latest_date}"
            )

        # Check dates are within the requested range
        if (
            first_date < expected_start
            or latest_date >= requested_end
        ):
            raise ValueError(
                f"Unexpected trading dates for {ticker}"
            )

        # Check consistency across all stocks
        if reference_dates is None:

            reference_dates = trading_dates

        elif trading_dates != reference_dates:

            missing_dates = reference_dates - trading_dates
            extra_dates = trading_dates - reference_dates

            print(
                f"WARNING: Trading dates differ for {ticker}."
            )

            print("Missing dates:", sorted(missing_dates))
            print("Extra dates:", sorted(extra_dates))

        print("First available date:", first_date)
        print("Latest available date:", latest_date)


        # =====================================
        # 7. Extract required business fields
        # =====================================

        records = []
        skipped_rows = 0

        for stock_date, row in df.iterrows():

            closing_price = float(row["Close"])

            # Skip invalid closing prices
            if (
                not math.isfinite(closing_price)
                or closing_price <= 0
            ):

                print(
                    f"WARNING: Skipping invalid closing price "
                    f"for {ticker} on {stock_date.date()}: "
                    f"{closing_price!r}"
                )

                skipped_rows += 1
                continue

            records.append((
                stock_id,
                stock_date.date(),
                round(closing_price, 6)
            ))

        # Fail if no valid prices exist for this stock
        if not records:
            raise ValueError(
                f"No valid closing prices returned for {ticker}"
            )

        all_records.extend(records)
        total_skipped_rows += skipped_rows

        print(
            f"{ticker}: {len(records)} valid records retrieved."
        )

        print(
            f"{ticker}: {skipped_rows} invalid rows skipped."
        )


    # =========================================
    # 8. Verify prepared records
    # =========================================

    if not all_records:
        raise ValueError(
            "No valid stock price records to load"
        )

    print("\nAll stock price source checks passed.")


    # =========================================
    # 9. Insert or update records in Neon
    # =========================================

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

            # Verify total records in Neon
            cur.execute("""
                SELECT COUNT(*)
                FROM raw.stock_prices;
            """)

            total_records = cur.fetchone()[0]


    # =========================================
    # 10. Display ingestion summary
    # =========================================

    print("\n--------------------------------")
    print("Stock price ingestion successful!")
    print("Stocks processed:", len(stocks))
    print("Reference trading dates:", len(reference_dates))
    print("Total records processed:", len(all_records))
    print("Invalid rows skipped:", total_skipped_rows)
    print("Total stock prices in Neon:", total_records)
    print("--------------------------------")

    if total_skipped_rows > 0:
        print(
            "WARNING: Some invalid rows were skipped. "
            "They will be fetched again on the next run."
        )

finally:

    # Close database connection
    conn.close()
