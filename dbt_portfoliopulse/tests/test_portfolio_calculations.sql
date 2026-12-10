-- Check the accuracy of portfolio calculations

SELECT *

FROM {{ ref('mart_portfolio_value') }}

WHERE shares_held IS NULL
   OR shares_held <= 0

   OR total_cost_usd IS NULL
   OR total_cost_usd <= 0

   OR closing_price_usd IS NULL
   OR closing_price_usd <= 0

   OR usd_ngn_rate IS NULL
   OR usd_ngn_rate <= 0

   OR market_value_usd IS DISTINCT FROM
       ROUND(
           shares_held * closing_price_usd,
           2
       )

   OR market_value_ngn IS DISTINCT FROM
       ROUND(
           shares_held * closing_price_usd
           * usd_ngn_rate,
           2
       )

   OR unrealized_gain_loss IS DISTINCT FROM
       ROUND(
           shares_held * closing_price_usd
           - total_cost_usd,
           2
       )

   OR return_percentage IS DISTINCT FROM
       ROUND(
           (
               shares_held * closing_price_usd
               - total_cost_usd
           )
           / NULLIF(total_cost_usd, 0) * 100,
           4
       )