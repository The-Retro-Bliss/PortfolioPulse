-- Portfolio currency comparison
-- Business question: What is the equivalent value of the investor's portfolio in USD and Nigerian Naira?

SELECT
    d.full_date AS valuation_date,

    MAX(p.usd_ngn_rate) AS usd_ngn_rate,

    ROUND(SUM(p.market_value_usd), 2)
        AS portfolio_value_usd,

    ROUND(SUM(p.market_value_ngn), 2)
        AS portfolio_value_ngn

FROM marts.mart_portfolio_value p

JOIN marts.dim_date d
    ON p.date_key = d.date_key

WHERE p.date_key = (
    SELECT MAX(date_key)
    FROM marts.mart_portfolio_value
)

GROUP BY d.full_date;