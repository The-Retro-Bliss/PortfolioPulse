import os
import random
import pandas as pd
import psycopg2

from pathlib import Path
from dotenv import load_dotenv


# Locate project folder
BASE_DIR = Path(__file__).resolve().parents[1]

# Load database credentials
load_dotenv(BASE_DIR / ".env")

POSTGRES_DSN = os.getenv("POSTGRES_DSN")

if not POSTGRES_DSN:
    raise ValueError("POSTGRES_DSN is missing")


# Make the fictional dataset reproducible
random.seed(42)


# Connect to Neon
conn = psycopg2.connect(POSTGRES_DSN)

try:

    with conn.cursor() as cur:

        # Retrieve historical stock prices
        cur.execute("""
            SELECT
                s.ticker,
                sp.stock_date,
                sp.closing_price

            FROM raw.stock_prices sp

            JOIN raw.stocks s
                ON sp.stock_id = s.stock_id

            ORDER BY s.ticker, sp.stock_date;
        """)

        records = cur.fetchall()

finally:

    conn.close()


# Convert records into a DataFrame
prices = pd.DataFrame(
    records,
    columns=[
        "ticker",
        "trade_date",
        "closing_price"
    ]
)

if prices.empty:
    raise ValueError("No historical stock prices found")


# Extract the year
prices["trade_date"] = pd.to_datetime(
    prices["trade_date"]
)

prices["year"] = prices["trade_date"].dt.year


# Generate fictional investment transactions
trades = []

for year in range(2022, 2027):

    for ticker in sorted(prices["ticker"].unique()):

        available_prices = prices[
            (prices["year"] == year) &
            (prices["ticker"] == ticker)
        ]

        if len(available_prices) < 4:
            raise ValueError(
                f"Insufficient prices for {ticker} in {year}"
            )

        # Select four trading dates per stock per year
        selected_prices = available_prices.sample(
            n=4,
            random_state=random.randint(1, 100000)
        )

        for row in selected_prices.itertuples(index=False):

            # Generate fictional share quantity
            shares_bought = random.randint(1, 25)

            # Use historical closing price as purchase price
            price_paid = round(
                float(row.closing_price), 6
            )

            trades.append({
                "trade_date": row.trade_date,
                "ticker": row.ticker,
                "shares_bought": shares_bought,
                "price_paid": price_paid
            })


# Convert trades into a DataFrame
trade_history = pd.DataFrame(trades)

# Sort transactions by date
trade_history = trade_history.sort_values(
    ["trade_date", "ticker"]
).reset_index(drop=True)


# Generate unique trade IDs
trade_history.insert(
    0,
    "trade_id",
    [
        f"TRD{i:04d}"
        for i in range(1, len(trade_history) + 1)
    ]
)

# Format trade dates
trade_history["trade_date"] = (
    trade_history["trade_date"].dt.strftime("%Y-%m-%d")
)


# Save the fictional trade history
OUTPUT_FILE = BASE_DIR / "data" / "trade_history.csv"

trade_history.to_csv(
    OUTPUT_FILE,
    index=False
)


# Display results
print("Trade history generated successfully!")
print("Total transactions:", len(trade_history))

print("\nTRANSACTION SUMMARY")
print(trade_history.groupby("ticker").size())

print("\nFirst five transactions:")
print(trade_history.head().to_string(index=False))

print("\nFile saved to:", OUTPUT_FILE)
