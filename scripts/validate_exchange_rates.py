import os
import psycopg2
import pandas as pd

from dotenv import load_dotenv


# Load database credentials
load_dotenv()

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

if not POSTGRES_DSN:
    raise ValueError("POSTGRES_DSN is missing")


# Connect to Neon
conn = psycopg2.connect(POSTGRES_DSN)

try:
    with conn.cursor() as cur:

        # Verify table structure
        cur.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'raw'
              AND table_name = 'exchange_rate'
            ORDER BY ordinal_position;
        """)

        columns = cur.fetchall()

        print("TABLE STRUCTURE")

        df = pd.DataFrame(
            columns,
            columns=["Column", "Data Type"]
        )

        print(df.to_string(index=False))

        expected_columns = {
            "rate_id",
            "base_currency",
            "quote_currency",
            "rate",
            "fetched_at",
            "source",
            "rate_date"
        }

        actual_columns = {
            column[0] for column in columns
        }

        missing_columns = expected_columns - actual_columns

        if missing_columns:
            raise ValueError(
                f"Missing columns: {missing_columns}"
            )


        # Check record count and date range
        cur.execute("""
            SELECT
                COUNT(*),
                MIN(rate_date),
                MAX(rate_date)
            FROM raw.exchange_rate;
        """)

        total, first_date, last_date = cur.fetchone()

        print("\nEXCHANGE RATE SUMMARY")
        print("Total records:", total)
        print("First date:", first_date)
        print("Last date:", last_date)


        # Data quality checks
        checks = {

            "Duplicate rate IDs": """
                SELECT COUNT(*)
                FROM (
                    SELECT rate_id
                    FROM raw.exchange_rate
                    GROUP BY rate_id
                    HAVING COUNT(*) > 1
                ) duplicates;
            """,

            "Duplicate dates": """
                SELECT COUNT(*)
                FROM (
                    SELECT rate_date
                    FROM raw.exchange_rate
                    GROUP BY rate_date
                    HAVING COUNT(*) > 1
                ) duplicates;
            """,

            "Records with missing values": """
                SELECT COUNT(*)
                FROM raw.exchange_rate
                WHERE rate_id IS NULL
                   OR base_currency IS NULL
                   OR quote_currency IS NULL
                   OR rate IS NULL
                   OR fetched_at IS NULL
                   OR source IS NULL
                   OR rate_date IS NULL;
            """,

            "Invalid exchange rates": """
                SELECT COUNT(*)
                FROM raw.exchange_rate
                WHERE rate <= 0
                   OR rate::text IN (
                       'NaN', 'Infinity', '-Infinity'
                   );
            """,

            "Incorrect currency pairs": """
                SELECT COUNT(*)
                FROM raw.exchange_rate
                WHERE base_currency IS DISTINCT FROM 'USD'
                   OR quote_currency IS DISTINCT FROM 'NGN';
            """,

            "Incorrect source": """
                SELECT COUNT(*)
                FROM raw.exchange_rate
                WHERE source IS DISTINCT FROM 'Frankfurter';
            """,

            "Incorrect rate IDs": """
                SELECT COUNT(*)
                FROM raw.exchange_rate
                WHERE rate_id IS DISTINCT FROM
                    TO_CHAR(
                        rate_date,
                        'YYYYMMDD'
                    )::bigint;
            """,

            "Stock prices without exchange rates": """
                SELECT COUNT(*)
                FROM raw.stock_prices sp
                LEFT JOIN raw.exchange_rate er
                    ON sp.stock_date = er.rate_date
                    AND er.base_currency = 'USD'
                    AND er.quote_currency = 'NGN'
                WHERE er.rate_date IS NULL;
            """
        }

        print("\nDATA QUALITY CHECKS")

        issues = 0

        for name, query in checks.items():

            cur.execute(query)

            result = cur.fetchone()[0]

            print(f"{name}: {result}")

            issues += result


        # Identify missing calendar dates
        cur.execute("""
            SELECT
                calendar.day::date,
                TO_CHAR(calendar.day, 'Day'),
                EXTRACT(ISODOW FROM calendar.day)

            FROM generate_series(
                '2022-01-01'::date,
                (
                    SELECT MAX(rate_date)
                    FROM raw.exchange_rate
                ),
                INTERVAL '1 day'
            ) AS calendar(day)

            LEFT JOIN raw.exchange_rate er
                ON calendar.day::date = er.rate_date

            WHERE er.rate_date IS NULL

            ORDER BY calendar.day;
        """)

        missing_dates = cur.fetchall()

        weekend_gaps = 0
        weekday_gaps = 0

        print("\nMISSING CALENDAR DATES")

        for missing_date, day_name, day_number in missing_dates:

            if day_number in (6, 7):

                weekend_gaps += 1

                print(
                    f"WARNING: {missing_date} "
                    f"({day_name.strip()}) - Weekend gap"
                )

            else:

                weekday_gaps += 1

                print(
                    f"ERROR: {missing_date} "
                    f"({day_name.strip()}) - Weekday gap"
                )

        print("\nMissing weekend dates:", weekend_gaps)
        print("Missing weekday dates:", weekday_gaps)

        issues += weekday_gaps


        # Calculate historical coverage
        if total > 0:

            expected_days = (
                last_date - first_date
            ).days + 1

            coverage = (
                (expected_days - len(missing_dates))
                / expected_days
            ) * 100

            print("\nExpected calendar dates:", expected_days)
            print(f"Historical coverage: {coverage:.2f}%")


        # Final validation result
        if total == 0 or issues > 0:

            raise ValueError(
                "Exchange rate validation failed."
            )

        if weekend_gaps > 0:

            print(
                "\nExchange rate validation successful "
                "with weekend warnings."
            )

        else:

            print(
                "\nExchange rate validation successful!"
            )

finally:
    conn.close()
