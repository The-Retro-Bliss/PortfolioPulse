-- Historical daily portfolio valuation
-- Business question: How has the investor's portfolio value changed over time?

SELECT
    d.full_date AS valuation_date,

    ROUND(SUM(p.total_cost_usd), 2)
        AS total_investment_usd,

    ROUND(SUM(p.market_value_usd), 2)
        AS portfolio_value_usd,

    ROUND(SUM(p.market_value_ngn), 2)
        AS portfolio_value_ngn,

    ROUND(SUM(p.unrealized_gain_loss), 2)
        AS unrealized_gain_loss_usd

FROM marts.mart_portfolio_value p

JOIN marts.dim_date d
    ON p.date_key = d.date_key

GROUP BY d.full_date

ORDER BY d.full_date;