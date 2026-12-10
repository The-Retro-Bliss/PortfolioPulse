-- Create raw schema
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