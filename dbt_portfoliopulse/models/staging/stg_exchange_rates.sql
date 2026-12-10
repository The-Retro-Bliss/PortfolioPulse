SELECT
    rate_id::BIGINT AS rate_id,

    UPPER(TRIM(base_currency)) AS base_currency,

    UPPER(TRIM(quote_currency)) AS quote_currency,

    rate::NUMERIC(18,6) AS rate,

    fetched_at::TIMESTAMPTZ AS fetched_at,

    TRIM(source) AS source,

    rate_date::DATE AS rate_date

FROM {{ source('raw', 'exchange_rate') }}