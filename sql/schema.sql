
-- Create schema

CREATE SCHEMA IF NOT EXISTS raw;


-- 1. Stocks table

CREATE TABLE IF NOT EXISTS raw.stocks (
    stock_id INTEGER PRIMARY KEY,
    stock_name VARCHAR(150) NOT NULL,
    ticker VARCHAR(20) UNIQUE NOT NULL,
    sector VARCHAR(100),
    currency VARCHAR(3) NOT NULL DEFAULT 'USD'
);


-- 2. Stock prices table

CREATE TABLE IF NOT EXISTS raw.stock_prices (
    stock_price_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    stock_id INTEGER NOT NULL,
    stock_date DATE NOT NULL,
    closing_price NUMERIC(18,6) NOT NULL,
    fetched_at TIMESTAMPTZ DEFAULT NOW(),

    FOREIGN KEY (stock_id)
        REFERENCES raw.stocks(stock_id),

    UNIQUE (stock_id, stock_date),

    CHECK (closing_price > 0)
);


-- 3. Trades table

CREATE TABLE IF NOT EXISTS raw.trades (
    trade_id VARCHAR(20) PRIMARY KEY,
    trade_date DATE NOT NULL,
    ticker VARCHAR(20) NOT NULL,
    shares_bought NUMERIC(18,6) NOT NULL,
    price_paid NUMERIC(18,6) NOT NULL,

    FOREIGN KEY (ticker)
        REFERENCES raw.stocks(ticker),

    CHECK (shares_bought > 0),
    CHECK (price_paid > 0)
);


-- 4. Exchange rate table

CREATE TABLE IF NOT EXISTS raw.exchange_rate (
    rate_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    base_currency VARCHAR(3) NOT NULL,
    quote_currency VARCHAR(3) NOT NULL,
    rate NUMERIC(18,6) NOT NULL,
    fetched_at TIMESTAMPTZ DEFAULT NOW(),
    source VARCHAR(100),
    rate_date DATE NOT NULL,

    UNIQUE (rate_date, base_currency, quote_currency),

    CHECK (rate > 0)
);
