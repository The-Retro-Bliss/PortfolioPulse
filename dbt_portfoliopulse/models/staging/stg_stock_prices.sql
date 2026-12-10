SELECT
    stock_price_id::BIGINT AS stock_price_id,
    stock_id::INTEGER AS stock_id,
    stock_date::DATE AS stock_date,
    closing_price::NUMERIC(18,6) AS closing_price,
    fetched_at::TIMESTAMPTZ AS fetched_at

FROM {{ source('raw', 'stock_prices') }}