# Architecture Documentation

## System Overview

The Market Data Pipeline is a serverless ETL system that collects daily market data for US and Australian stocks, ETFs, and commodities using yfinance, stores it in a Neon PostgreSQL database, and is deployed on AWS Lambda with EventBridge scheduling.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         AWS Cloud                                        │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│   ┌────────────────────┐     ┌─────────────────────────────────────┐    │
│   │   EventBridge      │────►│   Lambda Function                   │    │
│   │   (Cron: 4 AM UTC) │     │   - Daily Update                   │    │
│   └────────────────────┘     │   - Backfill Orchestrator           │    │
│                              └──────────────┬──────────────────────┘    │
│                                             │                           │
│                                             ▼                           │
│                              ┌──────────────────────────────┐          │
│                              │   Neon PostgreSQL            │          │
│                              │   (Serverless Database)      │          │
│                              └──────────────────────────────┘          │
│                                                                          │
│   ┌───────────────────────────────────────────────────────────────┐    │
│   │   CloudWatch Logs                                             │    │
│   │   CloudWatch Metrics                                          │    │
│   └───────────────────────────────────────────────────────────────┘    │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘

                        ┌─────────────────┐
                        │   Gmail SMTP    │
                        │   (Alerts)      │
                        └─────────────────┘
```

## Component Details

### EventBridge Scheduler
- Triggers daily update at 4:00 AM UTC (after US market close)
- Schedule expression: `cron(0 4 * * ? *)`
- Free tier includes unlimited schedules

### Lambda Functions

#### Daily Update Lambda
- **Memory**: 2048 MB
- **Timeout**: 15 minutes
- **Purpose**: Collects closing prices for all active tickers
- **Concurrency**: Processes tickers in chunks of 500

#### Backfill Lambda
- **Memory**: 2048 MB
- **Timeout**: 15 minutes
- **Purpose**: Historical data backfill in chunks
- **Invocation**: Called by orchestrator script

### Database Schema

#### assets table
```sql
CREATE TABLE assets (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(500),
    asset_type VARCHAR(20) NOT NULL,
    exchange VARCHAR(20) NOT NULL,
    country VARCHAR(10) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    sector VARCHAR(100),
    industry VARCHAR(200),
    market_cap BIGINT,
    list_status VARCHAR(10) DEFAULT 'active',
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

#### daily_prices table
```sql
CREATE TABLE daily_prices (
    id SERIAL PRIMARY KEY,
    asset_id INTEGER NOT NULL REFERENCES assets(id),
    price_date DATE NOT NULL,
    open_price DECIMAL(18,6),
    high_price DECIMAL(18,6),
    low_price DECIMAL(18,6),
    close_price DECIMAL(18,6),
    adjusted_close DECIMAL(18,6),
    volume BIGINT,
    dividend_amount DECIMAL(12,6) DEFAULT 0,
    split_ratio DECIMAL(8,4) DEFAULT 1,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    UNIQUE(asset_id, price_date)
);
```

### Data Flow

1. **Trigger**: EventBridge fires at 4:00 AM UTC
2. **Fetch**: Lambda fetches ticker list from database
3. **Retrieve**: yfinance downloads price data for each ticker
4. **Transform**: Data is validated and cleaned
5. **Load**: Prices upserted into PostgreSQL
6. **Alert**: Success/failure notification sent via Gmail

### Ticker Coverage

| Market | Exchanges | Est. Tickers |
|--------|-----------|--------------|
| US Stocks | NYSE, NASDAQ, AMEX | ~4,500 |
| AU Stocks | ASX | ~2,200 |
| ETFs | US + AU | ~500 |
| Commodities | Major contracts | ~50 |
| **Total** | | **~7,250** |

### Error Handling

1. **Retry Logic**: Exponential backoff for transient failures
2. **Rate Limiting**: 60 requests/minute to yfinance
3. **Chunking**: Failed tickers don't block others
4. **Logging**: Structured JSON logs in CloudWatch
5. **Alerting**: Email notifications on failures

### Monitoring

- **CloudWatch Logs**: Structured JSON logs
- **CloudWatch Metrics**: Custom ETL metrics
- **Gmail Alerts**: Immediate failure notifications
