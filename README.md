# market-data-pipeline

Automated ETL pipeline for collecting daily market data (US + AU stocks, ETFs, commodities) using yfinance, storing in Neon PostgreSQL, deployed on AWS Lambda with EventBridge scheduling.

## Features

- **Daily Updates**: Automatic price collection at 4:00 AM UTC
- **Historical Backfill**: Orchestrated bulk download of all available history
- **880+ Tickers**: S&P 500, NASDAQ-100, ASX 300, ETFs, Commodities (expandable via snapshots)
- **Serverless**: AWS Lambda + EventBridge (free tier covers all usage)
- **Monitoring**: Structured logging, Gmail alerts, Prometheus metrics
- **Resilient**: Retry logic, rate limiting, idempotent operations

## Architecture

```
EventBridge Cron (4:00 AM UTC)
         │
         ▼
┌─────────────────────┐
│  Daily Update Lambda│
│  (Processes 170     │
│   tickers in chunks)│
└─────────┬───────────┘
          │
          ▼
    Neon PostgreSQL
    (Serverless DB)
```

## Quick Start

### Prerequisites

- AWS Account
- Neon PostgreSQL Database
- Gmail Account (with App Password)
- Python 3.11+

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/market-data-pipeline.git
   cd market-data-pipeline
   ```

2. **Create Neon database**
   - Sign up at https://neon.tech
   - Create a new project
   - Copy connection string

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

4. **Setup database schema**

   Option A - Using SQL file:
   ```bash
   psql "YOUR_NEON_CONNECTION_STRING" -f scripts/setup_database.sql
   ```

   Option B - Using Python script:
   ```bash
   python scripts/setup_database.py
   ```

5. **Deploy to AWS**

   **Note**: For Lambda deployment, large dependencies (pandas, numpy, yfinance, sqlalchemy, asyncpg) should be packaged as a Lambda Layer to keep the deployment package small. See `lambda/requirements-lambda.txt` for core Lambda dependencies.

   ```bash
   cd terraform
   terraform init
   terraform apply
   ```

6. **Run initial backfill**
   ```bash
   python scripts/run_backfill.py
   ```

## Project Structure

```
market-data-pipeline/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
├── terraform/
│   ├── main.tf
│   ├── variables.tf
│   └── lambda.tf
├── src/
│   ├── config.py
│   ├── database/
│   ├── data/
│   ├── etl/
│   ├── monitoring/
│   └── utils/
├── tests/
├── scripts/
├── lambda/
└── docs/
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | Neon PostgreSQL connection string | Yes |
| `GMAIL_ADDRESS` | Gmail address for alerts | Yes |
| `GMAIL_APP_PASSWORD` | Gmail App Password | Yes |
| `ALERT_EMAIL` | Recipient email for alerts | Yes |
| `LOG_LEVEL` | Logging level (INFO/DEBUG) | No |
| `CHUNK_SIZE` | Tickers per Lambda invocation | No |

### Ticker Coverage

| Source | Market | Count |
|--------|--------|-------|
| S&P 500 | US (NYSE, NASDAQ) | ~503 |
| NASDAQ-100 | US (NASDAQ) | ~101 |
| ASX 300 | Australian (ASX) | ~295 |
| US ETFs | US | 33 |
| AU ETFs | Australian | 14 |
| Commodities | Futures | 15 |
| **Total (deduplicated)** | | **~882** |

Ticker lists are loaded from committed CSV snapshots (`src/data/ticker_lists/snapshots/`). To regenerate snapshots from live sources:

```bash
python scripts/generate_ticker_snapshots.py
```

This fetches current constituents from Wikipedia (S&P 500, NASDAQ-100) and Global X ETF holdings (ASX 300 proxy).

## Usage

### Daily Updates (Automatic)

Triggered by EventBridge at 4:00 AM UTC daily:
```bash
# Manual trigger
aws lambda invoke --function-name market-data-daily /dev/stdout
```

### Backfill (Manual)

Download all historical data:
```bash
python scripts/run_backfill.py
```

### Load Initial Tickers

Populate the assets table:
```bash
python scripts/initial_ticker_load.py
```

## Monitoring

### View Logs
```bash
# CloudWatch Logs
aws logs tail /aws/lambda/market-data-daily --follow
```

### Check Metrics
```bash
# Lambda metrics
aws cloudwatch get-metric-statistics \
  --namespace AWS/Lambda \
  --metric-name Invocations \
  --dimensions Name=FunctionName,Value=market-data-daily \
  --start-time 2025-01-01T00:00:00Z \
  --end-time 2025-01-02T00:00:00Z \
  --period 3600 \
  --statistics Sum
```

### Email Alerts

Configured for Gmail SMTP. Alerts sent on:
- ETL job failures
- High failure rates (>5% of tickers)
- Database connection issues

## Cost

| Service | Free Tier | Usage | Cost |
|---------|-----------|-------|------|
| Lambda | 1M requests/month | ~400/month | $0 |
| EventBridge | Free | 30/month | $0 |
| Neon PostgreSQL | 10GB storage | ~10GB | $0 |
| Gmail SMTP | Free | ~30 emails/month | $0 |
| **Total** | | | **$0/month** |

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Support

Open an issue on GitHub for questions or problems.
