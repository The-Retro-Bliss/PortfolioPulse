-- Check for duplicate portfolio identifiers

SELECT
    portfolio_value_id,
    COUNT(*) AS total_records

FROM {{ ref('mart_portfolio_value') }}

GROUP BY portfolio_value_id

HAVING COUNT(*) > 1