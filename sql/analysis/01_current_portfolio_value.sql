-- Current portfolio valuation
-- Business question: How much is the investor's portfolio currently worth, and how much profit or loss has been recorded?

SELECT
    d.full_date AS valuation_date,

    COUNT(DISTINCT p.stock_key) AS stocks_held,

    ROUND(SUM(p.total_cost_usd), 2)
        AS total_investment_usd,

    ROUND(SUM(p.market_value_usd), 2)
        AS portfolio_value_usd,

    ROUND(SUM(p.market_value_ngn), 2)
        AS portfolio_value_ngn,

    ROUND(SUM(p.unrealized_gain_loss), 2)
        AS total_gain_loss_usd,

    ROUND(
        SUM(p.unrealized_gain_loss)
        / NULLIF(SUM(p.total_cost_usd), 0)
        * 100,
        2
    ) AS portfolio_return_percentage

FROM marts.mart_portfolio_value p

JOIN marts.dim_date d
    ON p.date_key = d.date_key

WHERE p.date_key = (
    SELECT MAX(date_key)
    FROM marts.mart_portfolio_value
)

GROUP BY d.full_date;