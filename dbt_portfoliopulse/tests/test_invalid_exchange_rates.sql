-- Check for invalid exchange rates

SELECT *

FROM {{ ref('stg_exchange_rates') }}

WHERE rate IS NULL

   OR rate <= 0

   OR rate::TEXT IN (
       'NaN', 'Infinity', '-Infinity'
   )