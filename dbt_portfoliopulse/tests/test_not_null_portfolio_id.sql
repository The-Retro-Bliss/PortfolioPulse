-- Check for missing portfolio identifiers

SELECT *

FROM {{ ref('mart_portfolio_value') }}

WHERE portfolio_value_id IS NULL