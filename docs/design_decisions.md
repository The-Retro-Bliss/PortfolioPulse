## Source Data Structure and Data Quality Decisions

### Google Sheets Trade History

The trade history is ingested from Google Sheets into Neon PostgreSQL using Airbyte's native Google Sheets connector.

During database validation, I discovered that Airbyte stored `trade_date`, `shares_bought` and `price_paid` as character varying (VARCHAR) rather than their intended data types.

I decided to retain the original source data and correct these data types during dbt transformation. The trade date will be converted to DATE, while the number of shares bought and the price paid will be converted to NUMERIC.

This decision follows the ELT approach, where data is extracted and loaded before transformation.

### Exchange Rate Ingestion

A custom Airbyte connector was developed to retrieve historical USD/NGN exchange rates from the Frankfurter API.

The connector was configured to rename existing API fields and generate additional fields to match the original exchange rate table design.

The final table contains seven business columns: `rate_id`, `base_currency`, `quote_currency`, `rate`, `fetched_at`, `source` and `rate_date`.

A date-based numeric identifier was used for `rate_id` to ensure that the same exchange rate date retains the same identifier during repeated ingestion.

### Missing Exchange Rate Dates

During validation, two missing exchange rate dates were identified:

- November 18, 2023.
- January 20, 2024.

Both dates were Saturdays. Direct API testing established that Frankfurter did not return exchange rates for these dates.

The original source data will be retained without inserting artificial records. During dbt transformation, the last available exchange rate will be used for portfolio valuation on these dates.

Forward-filled values will be identified as estimates rather than actual source observations.

### Airbyte Metadata and Database Constraints

Airbyte automatically generates metadata columns in the tables it manages. These columns will be excluded from the business-facing staging models.

Airbyte-managed tables may not physically enforce all primary key, foreign key and NOT NULL constraints defined in the logical ERD. Data quality will therefore be enforced through validation scripts and dbt tests.

### Final Source Structure Verification

The database audit verified that all four source tables exist and contain all 22 expected business columns.

The remaining data type differences in the trade history table will be resolved during the transformation stage without modifying the original source tables.