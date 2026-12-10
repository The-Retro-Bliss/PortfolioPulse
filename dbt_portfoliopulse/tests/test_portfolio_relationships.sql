-- Check relationships between the mart
-- and both dimension tables

SELECT
    p.portfolio_value_id,
    p.stock_key,
    p.date_key

FROM {{ ref('mart_portfolio_value') }} p

LEFT JOIN {{ ref('dim_stock') }} s
    ON p.stock_key = s.stock_key

LEFT JOIN {{ ref('dim_date') }} d
    ON p.date_key = d.date_key

WHERE s.stock_key IS NULL
   OR d.date_key IS NULL