# PortfolioPulse

## Project Overview

PortfolioPulse is an end-to-end data engineering project designed to track the value of an investment portfolio in both US Dollars (USD) and Nigerian Naira (NGN).

The project covers ten selected US stocks, with historical data from 2022 to 2026.

## Project Objectives

- Collect historical and daily stock prices.
- Ingest manually recorded investment transactions.
- Collect historical and daily USD/NGN exchange rates.
- Calculate portfolio values and unrealized gains or losses.
- Automate the data pipeline.
- Visualize investment performance.

## Data Sources

- Yahoo Finance – Stock prices
- Google Sheets – Investment trade history
- Currency Exchange API – USD/NGN exchange rates

## Technologies Used

- Python
- yfinance
- Google Sheets
- Airbyte Cloud
- Neon PostgreSQL
- dbt Core
- GitHub Actions
- Docker
- Metabase

## Data Modelling

The source database follows a normalized design consisting of four tables:

- stocks
- stock_prices
- trades
- exchange_rate

The analytical model follows a star schema consisting of two dimension tables and one fact table:

- dim_stock
- dim_date
- mart_portfolio_value

## Project Status

Currently under development.