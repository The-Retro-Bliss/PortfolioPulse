import os
import requests
import psycopg2

from pathlib import Path
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal
from dotenv import load_dotenv
from psycopg2.extras import execute_values


# =========================================
# 1. Load environment variables
# =========================================

ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

if not POSTGRES_DSN:
    raise ValueError("POSTGRES_DSN is missing")


# =========================================
# 2. Configure the Frankfurter API
# =========================================

API_URL = "https://api.frankfurter.dev/v2/rates"

START_DATE = date(2022, 1, 1)

FETCHED_AT = datetime.now(timezone.utc)

END_DATE = FETCHED_AT.date()

params = {
    "base": "USD",
    "quotes": "NGN",
    "from": START_DATE.isoformat(),
    "to": END_DATE.isoformat()
}


# =========================================
# 3. Extract historical exchange rates
# =========================================

print("Fetching exchange rates from Frankfurter...")

print("Start date:", START_DATE)
print("End date:", END_DATE)

response = requests.get(
    API_URL,
    params=params,
    timeout=120
)

response.raise_for_status()

data = response.json(parse_float=Decimal)

if not isinstance(data, list) or not data:
    raise ValueError(
        "No valid exchange rate records returned"
    )

print(f"Retrieved {len(data)} exchange rate records.")


# =========================================
# 4. Validate and prepare API records
# =========================================

records = []

seen_dates = set()

required_fields = {
    "date",
    "base",
    "quote",
    "rate"
}

for item in data:

    if not required_fields.issubset(item):
        raise ValueError(
            "Missing required API response fields"
        )

    rate_date = date.fromisoformat(item["date"])

    base_currency = item["base"]
    quote_currency = item["quote"]

    rate = Decimal(str(item["rate"]))

    if base_currency != "USD" or quote_currency != "NGN":
        raise ValueError(
            f"Incorrect currency pair on {rate_date}"
        )

    if not rate.is_finite() or rate <= 0:
        raise ValueError(
            f"Invalid exchange rate on {rate_date}"
        )

    if not START_DATE <= rate_date <= END_DATE:
        raise ValueError(
            f"Unexpected exchange rate date: {rate_date}"
        )

    if rate_date in seen_dates:
        raise ValueError(
            f"Duplicate exchange rate date: {rate_date}"
        )

    seen_dates.add(rate_date)

    # Generate the same date-based ID used by Airbyte
    rate_id = int(rate_date.strftime("%Y%m%d"))

    records.append((
        rate_id,
        base_currency,
        quote_currency,
        rate,
        FETCHED_AT,
        "Frankfurter",
        rate_date
    ))


# =========================================
# 5. Check historical coverage
# =========================================

first_date = min(seen_dates)
last_date = max(seen_dates)

if first_date != START_DATE:
    raise ValueError(
        f"Unexpected historical start date: {first_date}"
    )

# Allow a short publication delay
if (END_DATE - last_date).days > 3:
    raise ValueError(
        f"Exchange rate data is outdated: {last_date}"
    )

missing_weekdays = []
missing_weekends = []

current_date = START_DATE

while current_date <= last_date:

    if current_date not in seen_dates:

        if current_date.weekday() >= 5:
            missing_weekends.append(current_date)

        else:
            missing_weekdays.append(current_date)

    current_date += timedelta(days=1)

if missing_weekdays:
    raise ValueError(
        f"Missing weekday exchange rates: {missing_weekdays}"
    )

for missing_date in missing_weekends:

    print(
        f"WARNING: Missing weekend rate on {missing_date}"
    )

print("API source validation successful!")
print("First available date:", first_date)
print("Latest available date:", last_date)


# =========================================
# 6. Connect to Neon
# =========================================

conn = psycopg2.connect(POSTGRES_DSN)

try:

    with conn:

        with conn.cursor() as cur:

            # Verify the target database
            cur.execute("SELECT current_database();")

            database = cur.fetchone()[0]

            if database != "portfoliopulse":
                raise ValueError(
                    f"Unexpected database: {database}"
                )

            # Verify that every stock trading date
            # has a rate in the incoming API data
            cur.execute("""
                SELECT DISTINCT stock_date
                FROM raw.stock_prices;
            """)

            stock_dates = {
                row[0] for row in cur.fetchall()
            }

            missing_stock_dates = stock_dates - seen_dates

            if missing_stock_dates:
                raise ValueError(
                    "Missing exchange rates for stock dates: "
                    f"{sorted(missing_stock_dates)}"
                )

            # Retrieve existing exchange rates
            cur.execute("""
                SELECT
                    rate_id,
                    base_currency,
                    quote_currency,
                    rate,
                    source,
                    rate_date
                FROM raw.exchange_rate;
            """)

            existing_rates = {
                row[0]: row[1:]
                for row in cur.fetchall()
            }

            inserted = 0
            updated = 0
            unchanged = 0

            records_to_load = []


            # =========================================
            # 7. Identify new and changed rates
            # =========================================

            for record in records:

                rate_id = record[0]

                if rate_id not in existing_rates:

                    inserted += 1
                    records_to_load.append(record)

                else:

                    old_values = existing_rates[rate_id]

                    new_values = (
                        record[1],
                        record[2],
                        record[3],
                        record[5],
                        record[6]
                    )

                    if old_values != new_values:

                        updated += 1
                        records_to_load.append(record)

                    else:

                        unchanged += 1


            # =========================================
            # 8. Insert or update exchange rates
            # =========================================

            if records_to_load:

                execute_values(cur, """
                    INSERT INTO raw.exchange_rate (
                        rate_id,
                        base_currency,
                        quote_currency,
                        rate,
                        fetched_at,
                        source,
                        rate_date
                    )

                    VALUES %s

                    ON CONFLICT (rate_id)

                    DO UPDATE SET
                        base_currency = EXCLUDED.base_currency,
                        quote_currency = EXCLUDED.quote_currency,
                        rate = EXCLUDED.rate,
                        fetched_at = EXCLUDED.fetched_at,
                        source = EXCLUDED.source,
                        rate_date = EXCLUDED.rate_date,

                        _airbyte_raw_id = NULL,
                        _airbyte_extracted_at = NULL,
                        _airbyte_meta = NULL,
                        _airbyte_generation_id = NULL;

                """, records_to_load, page_size=1000)

            # Identify historical records no longer
            # returned by the API
            incoming_ids = {
                record[0] for record in records
            }

            missing_source_ids = (
                set(existing_rates) - incoming_ids
            )

            if missing_source_ids:

                print(
                    "WARNING: "
                    f"{len(missing_source_ids)} existing rates "
                    "are absent from the API response. "
                    "These records have been retained."
                )

            # Verify final database record count
            cur.execute("""
                SELECT COUNT(*)
                FROM raw.exchange_rate;
            """)

            total_records = cur.fetchone()[0]


    # =========================================
    # 9. Display ingestion summary
    # =========================================

    print("\n--------------------------------")
    print("Exchange rate ingestion successful!")
    print("Source records:", len(records))
    print("New rates inserted:", inserted)
    print("Existing rates updated:", updated)
    print("Unchanged rates:", unchanged)
    print("Total exchange rates in Neon:", total_records)
    print("--------------------------------")


finally:
    conn.close()