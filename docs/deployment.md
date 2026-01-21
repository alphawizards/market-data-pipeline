# Deployment Guide

## Prerequisites

1. **AWS Account** with appropriate permissions
2. **Neon PostgreSQL** database
3. **Gmail Account** with App Password
4. **Python 3.11+** installed locally
5. **Terraform** installed locally

## Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/market-data-pipeline.git
cd market-data-pipeline
```

## Step 2: Create Neon Database

1. Go to https://neon.tech and sign up
2. Create a new project
3. Note the connection string (format: `postgresql://user:pass@host/db`)

## Step 3: Configure Gmail App Password

1. Go to https://myaccount.google.com/apppasswords
2. Create a new app password for "Mail"
3. Copy the 16-character password

## Step 4: Set Up Environment Variables

```bash
cp .env.example .env
# Edit .env with your credentials
```

Required variables:
- `DATABASE_URL`: Neon connection string
- `GMAIL_ADDRESS`: Your Gmail address
- `GMAIL_APP_PASSWORD`: Gmail App Password
- `ALERT_EMAIL`: Email to receive alerts

## Step 5: Initialize Database

```bash
# Using psql (install postgresql-client first)
psql "YOUR_NEON_CONNECTION_STRING" -f scripts/setup_database.sql

# Or using Python
python scripts/setup_database.py
```

## Step 6: Load Initial Tickers

```bash
python scripts/initial_ticker_load.py
```

## Step 7: Deploy to AWS

### Install Dependencies

```bash
pip install -r requirements.txt
pip install -r lambda/requirements-lambda.txt
```

### Build Lambda Package

```bash
# Create deployment zip
cd lambda
zip ../lambda/function.zip handler.py
cd ..
pip install -r lambda/requirements-lambda.txt -t lambda/
cd lambda
zip -r ../lambda/function.zip .
cd ..
```

### Deploy with Terraform

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

## Step 8: Test the Deployment

### Test Daily Update

```bash
aws lambda invoke --function-name market-data-daily-update /dev/stdout
```

### Check Logs

```bash
aws logs tail /aws/lambda/market-data-daily-update --follow
```

### Trigger Backfill

```bash
python scripts/run_backfill.py
```

## Step 9: Verify Data

```bash
# Connect to database
psql "YOUR_NEON_CONNECTION_STRING"

# Check asset count
SELECT COUNT(*) FROM assets;

# Check recent prices
SELECT * FROM daily_prices ORDER BY price_date DESC LIMIT 10;
```

## Configuration Options

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Neon PostgreSQL connection | Required |
| `GMAIL_ADDRESS` | Gmail for alerts | Required |
| `GMAIL_APP_PASSWORD` | Gmail App Password | Required |
| `ALERT_EMAIL` | Alert recipient | Required |
| `LOG_LEVEL` | Logging level | INFO |
| `CHUNK_SIZE` | Tickers per chunk | 500 |
| `MAX_RETRIES` | Max retry attempts | 3 |
| `YFINANCE_REQUESTS_PER_MINUTE` | Rate limit | 60 |

### Lambda Settings

Recommended settings:
- **Memory**: 2048 MB
- **Timeout**: 900 seconds (15 minutes)
- **Concurrency**: 10 (to stay within yfinance rate limits)

## Troubleshooting

### Lambda Execution Errors

Check CloudWatch logs:
```bash
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/market-data
aws logs tail /aws/lambda/market-data-daily-update --follow
```

### Database Connection Issues

1. Verify connection string format
2. Check Neon IP allowlist (add Lambda security group if needed)
3. Ensure SSL is enabled (`?sslmode=require`)

### Gmail Authentication Failures

1. Verify App Password is correct
2. Check that 2FA is enabled on Gmail account
3. Ensure no organizational policies blocking SMTP

### Rate Limit Errors

If yfinance rate limits are hit:
1. Reduce `YFINANCE_REQUESTS_PER_MINUTE`
2. Increase `CHUNK_SIZE` to process fewer tickers per invocation
3. Add delays between Lambda invocations
