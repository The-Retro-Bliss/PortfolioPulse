# PortfolioPulse

## A Global Investment Analytics Platform

PortfolioPulse is a capstone project developed during the Datafrik Data Engineering Cohort.

The idea behind this project is to help Nigerian investors track their investments in US stocks and understand how much their portfolio is worth in both Dollars (USD) and Naira (NGN).

We built a data pipeline that collects stock prices, investment transactions and exchange rates, stores them in a database, transforms the data and presents the results on a dashboard.

---

## Business Questions

The project was designed to answer the following questions:

1. What is the current value of the investment portfolio?
2. How has the portfolio value changed over time?
3. Which stocks have made gains or losses?
4. How is the investment spread across the different stocks?
5. What is the portfolio worth in Dollars and Naira?

---

## Selected Stocks

We selected ten US stocks from different sectors.

| Ticker | Company | Sector |
|---|---|---|
| AAPL | Apple | Technology |
| MSFT | Microsoft | Technology |
| NVDA | NVIDIA | Technology |
| AMZN | Amazon | Consumer Discretionary |
| GOOGL | Alphabet | Communication Services |
| TSLA | Tesla | Consumer Discretionary |
| JPM | JPMorgan Chase | Financials |
| KO | Coca-Cola | Consumer Staples |
| XOM | ExxonMobil | Energy |
| JNJ | Johnson & Johnson | Healthcare |

The trade history contains simulated investment transactions, while the stock prices and exchange rates are collected from external data sources.

Our historical data starts from January 2022.

---

## Data Sources

We worked with three main data sources.

| Source | What we collected |
|---|---|
| Yahoo Finance | Daily closing prices for the selected stocks |
| Google Sheets | Trade dates, tickers, shares bought and prices paid |
| Frankfurter API | Daily USD to NGN exchange rates |

We also created a stocks CSV file containing information about the ten selected companies.

---

## Tools Used

| Tool | Why we used it |
|---|---|
| Python | To collect, ingest and validate data |
| Airbyte Cloud | For the initial trade and exchange rate ingestion |
| Neon PostgreSQL | To store our data |
| dbt Core | To clean, combine and transform our data |
| GitHub Actions | To automate the pipeline |
| Docker | To run Metabase on our local system |
| Metabase | To create charts and dashboards |
| GitHub | To store and manage our project files |

---

## Project Architecture

```mermaid
flowchart TD
    A[Yahoo Finance]
    B[Google Sheets]
    C[Frankfurter API]

    A --> D[Python Ingestion]
    B --> D
    C --> D

    D --> E[Neon PostgreSQL]
    E --> F[Data Validation]
    F --> G[dbt Staging Models]
    G --> H[Dimensions and Portfolio Mart]
    H --> I[Metabase Dashboard]
    H --> J[dbt Tests]

    K[GitHub Actions] -. Automates .-> D
    K -. Automates .-> F
    K -. Automates .-> G
    K -. Automates .-> J
```

The project follows the ELT approach.

This means that we first extract the data from the different sources, load it into Neon and then transform it using dbt Core.

We used three database schemas:

- **raw:** Stores the ingested data.
- **staging:** Stores the cleaned and standardized data as views.
- **marts:** Stores the final tables used for analysis and reporting.

---

## 1. Data Modelling

Before we started ingestion, we designed the structure of our database to understand what each table would contain and how the tables would relate to one another.

### Source Tables

| Table | Purpose |
|---|---|
| stocks | Stores information about the ten selected stocks |
| stock_prices | Stores daily closing prices |
| trades | Stores investment transactions |
| exchange_rate | Stores daily USD/NGN exchange rates |

### Entity Relationship Diagram

![PortfolioPulse Source ERD](docs/PortfolioPulse_ERD.drawio.png)

### Table Relationships

The relationship between stocks and stock_prices is one-to-many because one stock can have several daily price records.

The relationship between stocks and trades is also one-to-many because one stock can be purchased several times.

We used stock_id to physically connect stocks and stock_prices in the database.

For the trades table, we used ticker to logically identify the stock purchased.

The exchange rate table does not have a physical foreign key connecting it to the other source tables. Instead, we match exchange rates to the applicable valuation dates during transformation.

This allows one exchange rate to be used to calculate the Naira value of several stock positions.

---

## 2. Data Ingestion

### Stock Price Ingestion

We used the yfinance Python library to collect historical and daily closing prices for the ten selected stocks.

The data is loaded into the stock_prices table in Neon.

Script:

`scripts/stock_prices_ingest.py`

### Trade History Ingestion

We created a simulated trade history containing 200 investment transactions and uploaded it to Google Sheets.

The trade history contains the following information:

- Trade ID
- Trade date
- Stock ticker
- Shares bought
- Price paid

The data is retrieved from Google Sheets using Python and loaded into the trades table in Neon.

Script:

`scripts/trades_ingest.py`

### Exchange Rate Ingestion

We used the Frankfurter API to collect historical USD to NGN exchange rates.

The data is loaded into the exchange_rate table in Neon.

Script:

`scripts/exchange_rates_ingest.py`

### Why We Changed from Airbyte to Python

We initially used Airbyte to ingest our Google Sheets trade history and exchange rate data.

Both ingestions were successful, including the custom Airbyte connector we created for the Frankfurter API.

However, we encountered restrictions when trying to access the Airbyte API for automation.

Following guidance from our facilitator, we decided to use Python for the daily ingestion of all three sources and GitHub Actions for automation.

We retained the data that was already ingested through Airbyte instead of deleting it and starting again.

The original exchange rate connector configuration is available in the airbyte folder.

### Ingestion Results

![Source Tables in Neon](docs/All_four_tables_ingested_into_neon.png)

![Successful Stock Ingestion](docs/stock_ingestion_success.png)

---

## 3. Data Transformation

We used dbt Core to prepare our data for analysis.

The raw data was already stored in Neon, but some of the columns needed cleaning and correction before they could be used.

For example, Airbyte stored some of our trade dates, quantities and prices as text.

We corrected these data types during transformation rather than changing the original source data.

### Staging Models

We created three staging models.

| Model | Purpose |
|---|---|
| stg_stock_prices | Cleans and prepares stock prices |
| stg_trades | Cleans trade records and corrects data types |
| stg_exchange_rates | Cleans and prepares exchange rates |

### Dimension Tables

Dimension tables provide additional information that helps us understand and group our data.

We created two dimension tables.

| Table | Purpose |
|---|---|
| dim_stock | Provides information about each stock and its sector |
| dim_date | Provides calendar information for daily analysis |

### Portfolio Value Mart

The mart_portfolio_value table is our main table for analysis.

It brings the relevant data together and calculates the value of each stock position on each applicable date.

```mermaid
erDiagram
    DIM_STOCK ||..o{ MART_PORTFOLIO_VALUE : stock_key
    DIM_DATE ||..o{ MART_PORTFOLIO_VALUE : date_key
```

The analytical tables use logical keys and relationships, which are checked through dbt tests.

### Portfolio Calculations

We calculated the following:

- **Shares held:** Total shares purchased up to a particular date.
- **Investment cost:** Total amount spent on purchasing the shares.
- **Market value in USD:** Shares held multiplied by the closing stock price.
- **Market value in NGN:** Market value in USD multiplied by the exchange rate.
- **Unrealized gain or loss:** Market value in USD minus the investment cost.
- **Return percentage:** Unrealized gain or loss divided by the investment cost, multiplied by 100.

### Handling Missing Data

Stock markets do not operate every day.

We also discovered that two historical weekend exchange rate records were missing from the Frankfurter API.

Instead of creating artificial records in the source tables, we used the last available stock price or exchange rate when calculating the portfolio value for dates without new observations.

---

## 4. Data Quality Checks

We carried out data validation to make sure that the information stored in our database was correct and suitable for analysis.

Our Python validation scripts check for:

- Duplicate records.
- Missing values.
- Invalid stock prices.
- Invalid exchange rates.
- Unknown stock tickers.
- Invalid dates and trade quantities.

We also created five separate dbt tests.

| Test | What it checks |
|---|---|
| test_not_null_portfolio_id | Checks for missing portfolio IDs |
| test_unique_portfolio_id | Checks for duplicate portfolio IDs |
| test_invalid_exchange_rates | Checks for invalid exchange rates |
| test_portfolio_relationships | Checks relationships between the analytical tables |
| test_portfolio_calculations | Checks whether the portfolio calculations are consistent |

All five dbt tests passed during implementation.

---

## 5. Pipeline Orchestration

We used GitHub Actions to automate our pipeline so that we do not have to run all the scripts manually every day.

The workflow is configured to run daily at 8:00 AM Nigerian time.

It can also be triggered manually.

### Workflow

```mermaid
flowchart TD
    A[GitHub Actions]
    B[Ingest Stock Prices]
    C[Ingest Trade History]
    D[Ingest Exchange Rates]
    E[Validate Data]
    F[Run dbt Models]
    G[Run dbt Tests]
    H[Pipeline Completed]

    A --> B --> C --> D --> E --> F --> G --> H
```

If any important step fails, the pipeline stops its normal execution and reports the error.

We also carried out a controlled failure test to confirm that the workflow reports errors properly.

After the failure test, we ran the workflow again successfully.

Workflow file:

`.github/workflows/stock_prices_ingest.yml`

![Successful Pipeline Execution](docs/orchestration_success.png)

![Pipeline Job Details](docs/orchestration_job_details.png)

---

## 6. Data Visualization

We installed the open-source version of Metabase using Docker.

Metabase connects directly to the analytical tables in Neon.

We created a dashboard called:

**PortfolioPulse – Global Investment Analytics**

The dashboard contains:

- A line chart showing portfolio value over time.
- A bar chart showing gains and losses by stock.
- A donut chart showing how the portfolio is allocated.
- Portfolio value in USD and NGN displayed side by side.
- Total investment cost.
- Total unrealized gain or loss.
- Portfolio return percentage.

These visualizations help us answer the business questions without having to write SQL queries every time.

The SQL queries used for the business analysis are saved in the sql/analysis folder.

---

## 7. Project Results

The following record counts were confirmed during implementation.

| Table | Number of Records |
|---|---:|
| stocks | 10 |
| stock_prices | 12,410 |
| trades | 200 |
| exchange_rate | 1,805 |
| dim_stock | 10 |
| dim_date | 1,806 |
| mart_portfolio_value | 17,234 |

These numbers may increase as the pipeline continues to run.

### Portfolio Performance

As of December 11, 2026:

| Metric | Value |
|---|---:|
| Portfolio Value in USD | $710,214.72 |
| Portfolio Value in NGN | ₦986,069,224.35 |
| Total Investment Cost | $536,373.98 |
| Unrealized Gain | $173,840.75 |
| Return Percentage | 32.41% |

The results are based on our simulated investment portfolio.

---

## 8. Project Folder Structure

```text
PortfolioPulse/
│
├── .github/workflows/     # GitHub Actions workflow
├── airbyte/               # Original Airbyte connector
├── data/                  # Stocks and trade history CSV files
├── dbt_portfoliopulse/     # dbt models, configuration and tests
├── docs/                  # ERD, screenshots and documentation
├── scripts/               # Python ingestion and validation scripts
├── sql/                   # Database scripts and analysis queries
├── .env.example           # Environment variable template
├── .gitignore             # Files excluded from Git
└── README.md
```

---

## 9. How to Run the Project

### Clone the Repository

```powershell
git clone https://github.com/The-Retro-Bliss/PortfolioPulse.git
cd PortfolioPulse
```

### Create and Activate a Virtual Environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install the Required Packages

```powershell
python -m pip install yfinance pandas psycopg2-binary python-dotenv requests
python -m pip install dbt-core==1.12.8 dbt-postgres==1.11.0
```

### Configure Environment Variables

Create a .env file using the .env.example template.

```powershell
Copy-Item .env.example .env
```

Add the Neon database connection string and Google Sheets CSV export URL.

```env
POSTGRES_DSN=YOUR_NEON_CONNECTION_STRING
GOOGLE_SHEET_CSV_URL=YOUR_GOOGLE_SHEET_CSV_EXPORT_URL
```

### Test the Database Connection

```powershell
python scripts/test_connection.py
```

### Set Up the Database

For a new database, review the schema.sql file and run the seed script.

```powershell
python scripts/seed_data.py
```

Confirm that all four source tables exist before proceeding.

The Airbyte migration script is only intended for databases containing the original Airbyte-managed tables.

### Run the Ingestion Scripts

```powershell
python scripts/stock_prices_ingest.py
python scripts/trades_ingest.py
python scripts/exchange_rates_ingest.py
```

### Validate the Data

```powershell
python scripts/validate_stock_prices.py
python scripts/validate_trades.py
python scripts/validate_exchange_rates.py
```

### Run dbt

```powershell
python scripts/run_dbt.py debug
python scripts/run_dbt.py run
python scripts/run_dbt.py test
```

You can also run the dbt models and tests together.

```powershell
python scripts/run_dbt.py build
```

### Configure GitHub Actions

Add the following repository secrets under Settings, Secrets and variables, Actions:

- POSTGRES_DSN
- GOOGLE_SHEET_CSV_URL

The workflow can be triggered manually from the Actions tab.

### Connect Metabase

Run Metabase using Docker.

The project uses the metabase/metabase:v0.65.8 image.

Open Metabase at:

http://localhost:3000

Connect to Neon using read-only database credentials and SSL.

Use the analytical tables and saved SQL queries to create the dashboard.

The complete project was tested on our existing database. A fresh database setup should also be verified before running the project in a new environment.

---

## 10. Database Security

Our database credentials and other sensitive information are stored in environment variables and GitHub Secrets.

These files are excluded from our public repository.

We also created a read-only database user for Metabase.

This prevents Metabase from changing or deleting our source data.

Read-only database access will be provided separately for assessment.

---

## 11. Project Limitations

- The investment transactions are simulated.
- The project focuses on stock purchases and unrealized gains or losses.
- Dividends, stock sales, brokerage fees and taxes are not included.
- Portfolio growth includes the effect of additional stock purchases.
- The dashboard is hosted locally and requires Docker to be running.

---

## 12. Conclusion

This project helped us understand how to bring data from different sources together to solve a business problem.

We gained practical experience in database modelling, Python ingestion, data validation, dbt transformation, pipeline automation and dashboard creation.

Although we encountered challenges during the implementation, especially with Airbyte automation and database configurations, we were able to resolve them and build a functional data pipeline.

---

## Acknowledgements

This project was developed as part of the Datafrik Data Engineering Cohort.

Special thanks to my tutor, Joseph Elijah and team members for their guidance, support and contributions throughout the project.