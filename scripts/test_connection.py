import os
import psycopg2
from dotenv import load_dotenv

# Load database credentials
load_dotenv()

# Get the connection string
dsn = os.getenv("POSTGRES_DSN")

if not dsn:
    raise ValueError("POSTGRES_DSN is missing")

# Connect to Neon
conn = psycopg2.connect(dsn)

try:
    with conn.cursor() as cur:
        cur.execute("SELECT current_database();")
        database = cur.fetchone()

        print("Connection successful!")
        print("Database:", database[0])

finally:
    conn.close()
