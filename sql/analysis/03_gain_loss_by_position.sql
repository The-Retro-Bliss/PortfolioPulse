-- Investment performance by stock
-- Business question: Which stocks are making the most profit or loss?

SELECT
    s.ticker,
    s.company_name,

    p.shares_held,

    ROUND(p.total_cost_usd, 2)
        AS investment_cost_usd,

    p.market_value_usd,

    p.unrealized_gain_loss
        AS gain_loss_usd,

    p.return_percentage

FROM marts.mart_portfolio_value p

JOIN marts.dim_stock s
    ON p.stock_key = s.stock_key

WHERE p.date_key = (
    SELECT MAX(date_key)
    FROM marts.mart_portfolio_value
)

ORDER BY p.unrealized_gain_loss DESC;