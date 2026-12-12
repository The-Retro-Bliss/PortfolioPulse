-- PortfolioPulse
-- Migrate existing Airbyte tables for Python ingestion.
-- Preserve all existing records and metadata columns.

BEGIN;

-- =========================================
-- 1. Update the trades table
-- =========================================

ALTER TABLE raw.trades
    ALTER COLUMN _airbyte_raw_id DROP NOT NULL,
    ALTER COLUMN _airbyte_extracted_at DROP NOT NULL,
    ALTER COLUMN _airbyte_meta DROP NOT NULL,
    ALTER COLUMN _airbyte_generation_id DROP NOT NULL;

-- Add primary key for duplicate prevention

ALTER TABLE raw.trades
    ADD CONSTRAINT trades_pkey
    PRIMARY KEY (trade_id);

-- =========================================
-- 2. Update the exchange rate table
-- =========================================

ALTER TABLE raw.exchange_rate
    ALTER COLUMN _airbyte_raw_id DROP NOT NULL,
    ALTER COLUMN _airbyte_extracted_at DROP NOT NULL,
    ALTER COLUMN _airbyte_meta DROP NOT NULL,
    ALTER COLUMN _airbyte_generation_id DROP NOT NULL;

-- Add primary key for duplicate prevention

ALTER TABLE raw.exchange_rate
    ADD CONSTRAINT exchange_rate_pkey
    PRIMARY KEY (rate_id);

-- Ensure one rate per currency pair and date

ALTER TABLE raw.exchange_rate
    ADD CONSTRAINT exchange_rate_pair_date_key
    UNIQUE (base_currency, quote_currency, rate_date);

-- =========================================
-- 3. Verify record counts before committing
-- =========================================

DO $$
BEGIN

    IF (SELECT COUNT(*) FROM raw.trades) <> 200 THEN
        RAISE EXCEPTION 'Unexpected trade record count';
    END IF;

    IF (SELECT COUNT(*) FROM raw.exchange_rate) <> 1804 THEN
        RAISE EXCEPTION 'Unexpected exchange rate record count';
    END IF;

END $$;

COMMIT;