-- Current portfolio allocation by stock
-- Business question: What percentage of the investor's portfolio is invested in each stock?

SELECT
    s.ticker,
    s.company_name,
    s.sector,

    p.market_value_usd,

    ROUND(
        p.market_value_usd
        / NULLIF(
            SUM(p.market_value_usd) OVER (),
            0
        ) * 100,
        2
    ) AS allocation_percentage

FROM marts.mart_portfolio_value p

JOIN marts.dim_stock s
    ON p.stock_key = s.stock_key

WHERE p.date_key = (
    SELECT MAX(date_key)
    FROM marts.mart_portfolio_value
)

ORDER BY allocation_percentage DESC;