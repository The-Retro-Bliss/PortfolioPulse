import os
import psycopg2

from dotenv import load_dotenv

load_dotenv()

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

conn = psycopg2.connect(POSTGRES_DSN)

try:
    with conn.cursor() as cur:

        cur.execute("""
            SELECT
                calendar.day::date AS missing_date,
                TO_CHAR(calendar.day, 'Day') AS day_name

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

            ORDER BY missing_date;
        """)

        records = cur.fetchall()

        print("MISSING EXCHANGE RATE DATES")
        print("---------------------------")

        for missing_date, day_name in records:
            print(missing_date, "-", day_name.strip())

        print("\nTotal missing dates:", len(records))

finally:
    conn.close()
