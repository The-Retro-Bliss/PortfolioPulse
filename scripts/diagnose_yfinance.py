import yfinance as yf
import pandas as pd

from datetime import datetime
from zoneinfo import ZoneInfo


# =========================================
# 1. Environment information
# =========================================

print("YFINANCE DIAGNOSTICS")
print("--------------------------------")

print("yfinance version:", yf.__version__)
print("pandas version:", pd.__version__)

print(
    "Current New York time:",
    datetime.now(ZoneInfo("America/New_York"))
)

print("--------------------------------")


# =========================================
# 2. Select stocks
# =========================================

tickers = ["AAPL", "MSFT", "NVDA"]


# =========================================
# 3. Retrieve recent daily prices
# =========================================

for ticker in tickers:

    print(f"\nDIAGNOSING {ticker}")

    stock = yf.Ticker(ticker)

    df = stock.history(
        period="5d",
        interval="1d",
        auto_adjust=False,
        keepna=True,
        repair=False,
        actions=False
    )

    if df.empty:
        print("WARNING: Empty response")
        continue

    print("\nRecent price data:")
    print(df.to_string())

    print("\nData timezone:")
    print(df.index.tz)

    print("\nMissing values per column:")
    print(df.isna().sum())

    print("\nRows with missing closing prices:")

    missing_close = df[df["Close"].isna()]

    if missing_close.empty:
        print("No missing closing prices.")
    else:
        print(missing_close.to_string())

    print("--------------------------------")
