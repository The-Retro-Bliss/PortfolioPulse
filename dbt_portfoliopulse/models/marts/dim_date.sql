WITH date_range AS (

    SELECT
        '2022-01-01'::DATE AS start_date,

        LEAST(
            (
                SELECT MAX(stock_date)
                FROM {{ ref('stg_stock_prices') }}
            ),
            (
                SELECT MAX(rate_date)
                FROM {{ ref('stg_exchange_rates') }}
            )
        ) AS end_date

),

calendar AS (

    SELECT
        GENERATE_SERIES(
            start_date,
            end_date,
            INTERVAL '1 day'
        )::DATE AS full_date

    FROM date_range

)

SELECT
    TO_CHAR(full_date, 'YYYYMMDD')::INTEGER AS date_key,

    full_date,

    EXTRACT(DAY FROM full_date)::INTEGER AS day,

    EXTRACT(MONTH FROM full_date)::INTEGER AS month,

    TO_CHAR(full_date, 'FMMonth') AS month_name,

    EXTRACT(QUARTER FROM full_date)::INTEGER AS quarter,

    EXTRACT(YEAR FROM full_date)::INTEGER AS year,

    TO_CHAR(full_date, 'FMDay') AS day_name,

    CASE
        WHEN EXTRACT(ISODOW FROM full_date) IN (6, 7)
        THEN TRUE
        ELSE FALSE
    END AS is_weekend

FROM calendar