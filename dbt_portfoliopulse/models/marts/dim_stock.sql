SELECT
    stock_id::INTEGER AS stock_key,

    UPPER(TRIM(ticker)) AS ticker,

    TRIM(stock_name) AS company_name,

    TRIM(sector) AS sector,

    UPPER(TRIM(currency)) AS currency

FROM {{ source('raw', 'stocks') }}