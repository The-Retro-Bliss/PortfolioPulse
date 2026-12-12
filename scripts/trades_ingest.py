import os
import requests
import pandas as pd
import psycopg2

from io import StringIO
from pathlib import Path
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from psycopg2.extras import execute_values

# =========================================
# 1. Load environment variables
# =========================================

ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")

POSTGRES_DSN = os.getenv("POSTGRES_DSN")
GOOGLE_SHEET_CSV_URL = os.getenv("GOOGLE_SHEET_CSV_URL")

if not POSTGRES_DSN:
    raise ValueError("POSTGRES_DSN is missing")

if not GOOGLE_SHEET_CSV_URL:
    raise ValueError("GOOGLE_SHEET_CSV_URL is missing")

# =========================================
# 2. Extract data from Google Sheets
# =========================================

print("Fetching trade history from Google Sheets...")

response = requests.get(
    GOOGLE_SHEET_CSV_URL,
    timeout=60
)

response.raise_for_status()

df = pd.read_csv(
    StringIO(response.text),
    dtype=str,
    keep_default_na=False
)

print(f"Retrieved {len(df)} trade records.")

# =========================================
# 3. Validate the spreadsheet structure
# =========================================

required_columns = [
    "trade_id",
    "ticker",
    "trade_date",
    "shares_bought",
    "price_paid"
]

missing_columns = set(required_columns) - set(df.columns)

if missing_columns:
    raise ValueError(
        f"Missing spreadsheet columns: {missing_columns}"
    )

if df.empty:
    raise ValueError("Google Sheet contains no trade records")

# Retain only our required business columns
df = df[required_columns].copy()

# Remove unnecessary spaces
for column in required_columns:
    df[column] = df[column].str.strip()

# Standardize stock tickers
df["ticker"] = df["ticker"].str.upper()

# =========================================
# 4. Validate the trade records
# =========================================

# Check missing values
if (df == "").any().any():
    raise ValueError(
        "Missing values detected in Google Sheets"
    )

# Check duplicate trade IDs
if df["trade_id"].duplicated().any():
    raise ValueError(
        "Duplicate trade IDs detected in Google Sheets"
    )

start_date = date(2022, 1, 1)

today = datetime.now(
    ZoneInfo("America/New_York")
).date()

records = []

for row in df.itertuples(index=False):

    trade_date = date.fromisoformat(row.trade_date)

    shares_bought = Decimal(row.shares_bought)
    price_paid = Decimal(row.price_paid)

    # Validate dates
    if not start_date <= trade_date <= today:
        raise ValueError(
            f"Invalid trade date: {row.trade_id}"
        )

    # Validate quantities
    if not shares_bought.is_finite() or shares_bought <= 0:
        raise ValueError(
            f"Invalid share quantity: {row.trade_id}"
        )

    # Validate purchase prices
    if not price_paid.is_finite() or price_paid <= 0:
        raise ValueError(
            f"Invalid purchase price: {row.trade_id}"
        )

    # Preserve VARCHAR compatibility in raw.trades
    records.append((
        row.trade_id,
        row.ticker,
        trade_date.isoformat(),
        row.shares_bought,
        row.price_paid
    ))

print("Google Sheets source validation successful!")

# =========================================
# 5. Connect to Neon
# =========================================

conn = psycopg2.connect(POSTGRES_DSN)

try:

    with conn:

        with conn.cursor() as cur:

            # Verify that we are using the correct database
            cur.execute("SELECT current_database();")

            database = cur.fetchone()[0]

            if database != "portfoliopulse":
                raise ValueError(
                    f"Unexpected database: {database}"
                )

            # Retrieve valid stock tickers
            cur.execute("""
                SELECT ticker
                FROM raw.stocks;
            """)

            valid_tickers = {
                row[0] for row in cur.fetchall()
            }

            unknown_tickers = (
                set(df["ticker"]) - valid_tickers
            )

            if unknown_tickers:
                raise ValueError(
                    f"Unknown stock tickers: {unknown_tickers}"
                )

            # Retrieve existing trades
            cur.execute("""
                SELECT
                    trade_id,
                    ticker,
                    trade_date,
                    shares_bought,
                    price_paid
                FROM raw.trades;
            """)

            existing_trades = {
                row[0]: row[1:]
                for row in cur.fetchall()
            }

            inserted = 0
            updated = 0
            unchanged = 0

            records_to_load = []

            # =========================================
            # 6. Identify new and changed trades
            # =========================================

            for record in records:

                trade_id = record[0]

                if trade_id not in existing_trades:

                    inserted += 1
                    records_to_load.append(record)

                else:

                    existing = existing_trades[trade_id]

                    old_values = (
                        existing[0].strip().upper(),
                        date.fromisoformat(
                            existing[1].strip()
                        ),
                        Decimal(existing[2]),
                        Decimal(existing[3])
                    )

                    new_values = (
                        record[1],
                        date.fromisoformat(record[2]),
                        Decimal(record[3]),
                        Decimal(record[4])
                    )

                    if old_values != new_values:

                        updated += 1
                        records_to_load.append(record)

                    else:

                        unchanged += 1

            # =========================================
            # 7. Insert or update trade records
            # =========================================

            if records_to_load:

                execute_values(cur, """
                    INSERT INTO raw.trades (
                        trade_id,
                        ticker,
                        trade_date,
                        shares_bought,
                        price_paid
                    )

                    VALUES %s

                    ON CONFLICT (trade_id)

                    DO UPDATE SET
                        ticker = EXCLUDED.ticker,
                        trade_date = EXCLUDED.trade_date,
                        shares_bought = EXCLUDED.shares_bought,
                        price_paid = EXCLUDED.price_paid,

                        _airbyte_raw_id = NULL,
                        _airbyte_extracted_at = NULL,
                        _airbyte_meta = NULL,
                        _airbyte_generation_id = NULL;

                """, records_to_load, page_size=1000)

            # Verify final record count
            cur.execute("""
                SELECT COUNT(*)
                FROM raw.trades;
            """)

            total_records = cur.fetchone()[0]

            # Report existing IDs missing from the sheet
            missing_source_ids = (
                set(existing_trades) - set(df["trade_id"])
            )

            if missing_source_ids:
                print(
                    "WARNING: "
                    f"{len(missing_source_ids)} existing trades "
                    "are absent from Google Sheets. "
                    "These records have been retained."
                )

    # =========================================
    # 8. Display ingestion results
    # =========================================

    print("\n--------------------------------")
    print("Trade ingestion successful!")
    print("Source records:", len(records))
    print("New trades inserted:", inserted)
    print("Existing trades updated:", updated)
    print("Unchanged trades:", unchanged)
    print("Total trades in Neon:", total_records)
    print("--------------------------------")

finally:
    conn.close()