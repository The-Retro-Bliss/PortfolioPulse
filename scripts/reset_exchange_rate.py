import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

conn = psycopg2.connect(POSTGRES_DSN)

try:
    with conn:
        with conn.cursor() as cur:

            cur.execute("""
                DROP TABLE IF EXISTS raw.exchange_rate;
            """)

    print("Exchange rate table removed successfully.")

finally:
    conn.close()