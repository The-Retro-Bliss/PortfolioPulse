import yfinance as yf

# Select Apple stock
stock = yf.Ticker("AAPL")

# Retrieve historical stock prices
df = stock.history(
    start="2022-01-01",
    interval="1d",
    auto_adjust=False
)

# Display the data
print(df.head())
print(df.tail())

print("Total records:", len(df))