WITH daily_trades AS (

    -- Step 1: Aggregate daily purchases

    SELECT
        s.stock_key,
        t.trade_date,

        SUM(t.shares_bought) AS shares_purchased,

        SUM(t.shares_bought * t.price_paid)
            AS investment_cost

    FROM {{ ref('stg_trades') }} t

    INNER JOIN {{ ref('dim_stock') }} s
        ON t.ticker = s.ticker

    GROUP BY
        s.stock_key,
        t.trade_date

),

stock_calendar AS (

    -- Step 2: Create a calendar for each stock

    SELECT
        s.stock_key,
        d.date_key,
        d.full_date

    FROM {{ ref('dim_stock') }} s

    CROSS JOIN {{ ref('dim_date') }} d

),

daily_holdings AS (

    -- Step 3: Calculate cumulative shares and cost

    SELECT
        c.stock_key,
        c.date_key,
        c.full_date,

        SUM(
            COALESCE(t.shares_purchased, 0)
        ) OVER (
            PARTITION BY c.stock_key
            ORDER BY c.full_date
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ) AS shares_held,

        SUM(
            COALESCE(t.investment_cost, 0)
        ) OVER (
            PARTITION BY c.stock_key
            ORDER BY c.full_date
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ) AS total_cost_usd

    FROM stock_calendar c

    LEFT JOIN daily_trades t
        ON c.stock_key = t.stock_key
        AND c.full_date = t.trade_date

),

daily_valuation AS (

    -- Step 4: Find the latest available prices and rates

    SELECT
        h.stock_key,
        h.date_key,
        h.shares_held,
        h.total_cost_usd,

        p.closing_price AS closing_price_usd,

        fx.rate AS usd_ngn_rate

    FROM daily_holdings h

    LEFT JOIN LATERAL (

        SELECT closing_price

        FROM {{ ref('stg_stock_prices') }} sp

        WHERE sp.stock_id = h.stock_key
          AND sp.stock_date <= h.full_date

        ORDER BY sp.stock_date DESC

        LIMIT 1

    ) p ON TRUE

    LEFT JOIN LATERAL (

        SELECT rate

        FROM {{ ref('stg_exchange_rates') }} er

        WHERE er.base_currency = 'USD'
          AND er.quote_currency = 'NGN'
          AND er.rate_date <= h.full_date

        ORDER BY er.rate_date DESC

        LIMIT 1

    ) fx ON TRUE

    WHERE h.shares_held > 0

)

-- Step 5: Calculate final portfolio metrics

SELECT
    (
        stock_key::BIGINT * 100000000
        + date_key::BIGINT
    ) AS portfolio_value_id,

    stock_key,

    date_key,

    shares_held,

    closing_price_usd,

    total_cost_usd,

    usd_ngn_rate,

    ROUND(
        shares_held * closing_price_usd,
        2
    ) AS market_value_usd,

    ROUND(
        shares_held * closing_price_usd * usd_ngn_rate,
        2
    ) AS market_value_ngn,

    ROUND(
        (shares_held * closing_price_usd)
        - total_cost_usd,
        2
    ) AS unrealized_gain_loss,

    ROUND(
        (
            (shares_held * closing_price_usd)
            - total_cost_usd
        )
        / NULLIF(total_cost_usd, 0) * 100,
        4
    ) AS return_percentage

FROM daily_valuation