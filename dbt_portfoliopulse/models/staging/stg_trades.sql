SELECT
    TRIM(trade_id) AS trade_id,

    TRIM(trade_date)::DATE AS trade_date,

    UPPER(TRIM(ticker)) AS ticker,

    TRIM(shares_bought)::NUMERIC(18,6) AS shares_bought,

    TRIM(price_paid)::NUMERIC(18,6) AS price_paid

FROM {{ source('raw', 'trades') }}