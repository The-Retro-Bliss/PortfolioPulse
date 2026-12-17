# PortfolioPulse Design Decisions

We built PortfolioPulse to help Nigerian investors understand the value of their US stock investments in both Dollars and Naira. Our aim was to keep the project simple, reduce data duplication and make the data easy to analyse.

## Database Design and Relationships

We chose Neon PostgreSQL because it allows us to store our data in a cloud database without setting up a separate database server on our local systems.

We created four source tables: stocks, stock_prices, trades and exchange_rate. We stored stock information separately to avoid repeating company details in every price or trade record.

The relationship between stocks and stock_prices is one-to-many because one stock can have several daily price records.

The relationship between stocks and trades is also one-to-many because one stock can be purchased several times.

We connected stocks and stock_prices using stock_id as a foreign key, while trades are logically linked to stocks using ticker.

The exchange rate table does not require a physical foreign key. Instead, exchange rates are matched to the applicable dates during transformation. This allows one exchange rate to be used to calculate the Naira value of several stock positions.

There was no need to create a many-to-many relationship in our current design.

## Data Ingestion and Automation

We initially used Airbyte to ingest our Google Sheets trade history and exchange rate data. However, we encountered restrictions when trying to access the Airbyte API for automation.

Following guidance from our facilitator, we decided to use Python for all three daily ingestions.

We retained the data already ingested through Airbyte and adjusted the database tables to support Python ingestion without creating duplicate records.

We used GitHub Actions to automate the pipeline, which is configured to run daily at 8:00 AM Nigerian time. This reduces manual work and allows us to identify when any part of the pipeline fails.

## Data Transformation

We used dbt Core to clean and prepare our data for analysis.

We created staging models to correct data types, standardize the data and exclude unnecessary Airbyte metadata from our analytical tables.

We created two dimension tables, dim_stock and dim_date. These tables make it easier to group and analyse our data by company, sector and date.

The mart_portfolio_value table brings the relevant information together to calculate daily portfolio values, investment costs, unrealized gains or losses and return percentages.

We used a star schema because it makes the final data easier to understand and use for reporting.

## Handling Missing Data

Stock markets do not operate every day. We also discovered that two historical weekend exchange rates were missing from the Frankfurter API:

- November 18, 2023.
- January 20, 2024.

Rather than creating artificial records in our source tables, we decided to use the last available stock price or exchange rate for dates without new observations.

This allows us to calculate daily portfolio values while preserving the original source data.

## Data Quality and Visualization

We introduced primary keys, unique constraints, Python validation scripts and five dbt tests to check the quality and consistency of our data.

The relationships in our analytical tables are logical relationships and are validated through dbt tests rather than physical foreign key constraints.

We chose Metabase because it is open source, easy to use and allows us to present our findings through charts and dashboards.

We also created a read-only database user for Metabase to prevent it from changing or deleting our data.

Overall, our design decisions were based on keeping the project simple, reducing data duplication, maintaining data quality and making the pipeline easy to automate and maintain.