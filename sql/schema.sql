-- PortfolioPulse Database Schema
-- Creates the four raw tables required for ingestion.

CREATE SCHEMA IF NOT EXISTS raw;


-- =========================================
-- 1. Stocks table
-- =========================================

CREATE TABLE IF NOT EXISTS raw.stocks (
    stock_id INTEGER PRIMARY KEY,
    stock_name VARCHAR(150) NOT NULL,
    ticker VARCHAR(20) UNIQUE NOT NULL,
    sector VARCHAR(100),
    currency VARCHAR(3) NOT NULL DEFAULT 'USD'
);


-- =========================================
-- 2. Stock prices table
-- =========================================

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


-- =========================================
-- 3. Trades table
-- =========================================

CREATE TABLE IF NOT EXISTS raw.trades (

    -- Legacy Airbyte ingestion metadata
    _airbyte_raw_id VARCHAR,
    _airbyte_extracted_at TIMESTAMPTZ,
    _airbyte_meta JSONB,
    _airbyte_generation_id BIGINT,

    -- Business columns
    ticker VARCHAR,
    trade_id VARCHAR PRIMARY KEY,
    price_paid VARCHAR,
    trade_date VARCHAR,
    shares_bought VARCHAR
);


-- =========================================
-- 4. Exchange rate table
-- =========================================

CREATE TABLE IF NOT EXISTS raw.exchange_rate (

    -- Legacy Airbyte ingestion metadata
    _airbyte_raw_id VARCHAR,
    _airbyte_extracted_at TIMESTAMPTZ,
    _airbyte_meta JSONB,
    _airbyte_generation_id BIGINT,

    -- Business columns
    rate NUMERIC,
    source VARCHAR,
    rate_id BIGINT PRIMARY KEY,
    rate_date DATE,
    fetched_at TIMESTAMPTZ,
    base_currency VARCHAR,
    quote_currency VARCHAR,

    CONSTRAINT exchange_rate_pair_date_key
        UNIQUE (base_currency, quote_currency, rate_date)
);