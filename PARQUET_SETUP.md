# Parquet File Setup Guide

## Overview

The Mastercard Query Chatbot is configured to work with Parquet files as the primary data source. The system uses **DuckDB** to execute SQL queries directly on Parquet files, providing fast analytical queries without requiring a traditional database server.

## Current Dataset

Your `example_dataset.parquet` file contains:
- **11.5 million transactions**
- **16 columns** of transaction data

### Available Columns

- `transaction_id` - Unique transaction identifier
- `transaction_timestamp` - Date and time of transaction
- `card_id` - Card identifier
- `expiry_date` - Card expiry date
- `issuer_bank_name` - Bank that issued the card
- `merchant_id` - Merchant identifier
- `merchant_mcc` - Merchant category code
- `mcc_category` - Category description
- `merchant_city` - City where transaction occurred
- `transaction_type` - Type of transaction
- `transaction_amount_kzt` - Amount in KZT (Kazakhstani Tenge)
- `original_amount` - Original transaction amount
- `transaction_currency` - Currency code
- `acquirer_country_iso` - Country ISO code
- `pos_entry_mode` - Point of sale entry mode
- `wallet_type` - Wallet type (e.g., Apple Pay, Bank's QR)

## Configuration

### .env File

```env
DATABASE_TYPE=parquet
PARQUET_FILE_PATH=example_dataset.parquet
OPENAI_API_KEY=your_openai_api_key
```

### Using a Different Parquet File

1. Place your Parquet file in the project root (or provide full path)
2. Update `PARQUET_FILE_PATH` in `.env`:
   ```env
   PARQUET_FILE_PATH=path/to/your/file.parquet
   ```

## Example Queries

Once configured, you can ask questions like:

- "Show me all transactions from last month"
- "What is the total transaction amount?"
- "Count transactions by merchant category"
- "Show transactions from Almaty"
- "What is the average transaction amount?"
- "List top 10 merchants by transaction count"
- "Show transactions using Apple Pay"
- "What is the total revenue by city?"

## How It Works

1. **DuckDB Connection**: The system creates a DuckDB connection
2. **View Creation**: The Parquet file is registered as a view called `transactions`
3. **SQL Execution**: Natural language queries are translated to SQL
4. **Query Execution**: DuckDB executes SQL directly on the Parquet file
5. **Results**: Data is returned in the requested format (table, chart, or text)

## Performance

- DuckDB is optimized for analytical queries on Parquet files
- Queries are executed in-memory for fast results
- Large datasets (millions of rows) are handled efficiently
- Automatic LIMIT clauses prevent overwhelming result sets

## Switching to Traditional Database

If you want to use a traditional database instead:

1. Update `.env`:
   ```env
   DATABASE_TYPE=postgresql  # or mysql, snowflake, sqlite
   DATABASE_HOST=localhost
   DATABASE_PORT=5432
   # ... other connection details
   ```

2. Restart the backend server

The system will automatically switch to the configured database type.

