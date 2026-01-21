# Monitoring Guide

## Overview

The Market Data Pipeline includes comprehensive monitoring through:
- **Structured JSON Logging** to CloudWatch
- **Prometheus Metrics** for custom observability
- **Email Alerts** via Gmail SMTP

## Logging

### Log Format

All logs are structured JSON:
```json
{
  "timestamp": "2024-01-15T04:00:00.000Z",
  "level": "INFO",
  "logger": "src.etl.daily_pipeline",
  "message": "Starting daily pipeline for 2024-01-15",
  "job_id": 123,
  "job_type": "daily_update"
}
```

### Log Levels

| Level | Description |
|-------|-------------|
| DEBUG | Detailed debugging info |
| INFO | General operation info |
| WARNING | Non-critical issues |
| ERROR | Operation failures |

### Viewing Logs

```bash
# Tail real-time logs
aws logs tail /aws/lambda/market-data-daily-update --follow

# Search for errors
aws logs filter-log-events \
  --log-group-name /aws/lambda/market-data-daily-update \
  --filter-pattern "ERROR" \
  --start-time 1705305600000
```

## Metrics

### Custom Prometheus Metrics

#### ETL Metrics
- `etl_runs_total{job_type, status}`: Total ETL runs by type and status
- `etl_duration_seconds{job_type}`: ETL run duration histogram
- `etl_records_processed_total{job_type}`: Records processed
- `etl_records_inserted_total{job_type}`: Records inserted
- `etl_records_failed_total{job_type}`: Failed records

#### Pipeline Metrics
- `active_tickers`: Number of active tickers
- `tickers_processed`: Tickers processed in current run
- `prices_fetched_total`: Total prices fetched from yfinance
- `prices_inserted_total`: Total prices inserted to database

#### System Metrics
- `database_connections`: Active database connections

### Viewing Metrics

```bash
# Lambda metrics
aws cloudwatch get-metric-statistics \
  --namespace "Custom/ETL" \
  --metric-name "etl_duration_seconds" \
  --dimensions Name=job_type,Value=daily_update \
  --start-time 2024-01-15T00:00:00Z \
  --end-time 2024-01-16T00:00:00Z \
  --period 3600 \
  --statistics Average,Maximum,Minimum
```

## Alerting

### Alert Types

| Type | Trigger | Notification |
|------|---------|--------------|
| ETL Failure | Any ETL job fails | Email |
| High Failure Rate | >5% tickers fail | Email |
| Database Issues | Connection failures | Email |
| Partial Success | Some tickers fail | Email (optional) |

### Configuring Alerts

Set environment variables:
```bash
export GMAIL_ADDRESS=your.email@gmail.com
export GMAIL_APP_PASSWORD=your_app_password
export ALERT_EMAIL=recipient@email.com
export ALERT_ON_FAILURE=true
export ALERT_ON_PARTIAL_SUCCESS=true
export FAILURE_THRESHOLD_PERCENT=5
```

### Alert Email Format

Alerts are sent with:
- **Subject**: `[Market Data] <Alert Title>`
- **Body**: HTML formatted with status, message, and details

Example alert:
```
Status: SUCCESS/FAILURE
Title: Daily Update Completed
Message: Date: 2024-01-15
        Processed: 7250
        Inserted: 7200
        Failed: 50
        Duration: 480.50s
```

## CloudWatch Dashboards

### Recommended Dashboard Widgets

1. **ETL Success Rate**: Line chart of success/failure over time
2. **Records Processed**: Stacked area chart by ticker type
3. **Duration Trend**: Line chart of ETL duration
4. **Error Count**: Number count of errors per hour
5. **Active Tickers**: Gauge showing active tickers

### Sample Dashboard JSON

```json
{
  "widgets": [
    {
      "type": "metric",
      "properties": {
        "metrics": [
          ["Custom/ETL", "etl_runs_total", "job_type", "daily_update", "status", "success"]
        ],
        "period": 300,
        "stat": "Sum",
        "region": "us-east-1"
      }
    }
  ]
}
```

## Health Checks

### Database Health

```python
from src.database.connection import get_engine

engine = get_engine()
with engine.connect() as conn:
    result = conn.execute("SELECT 1")
    print("Database is healthy")
```

### Lambda Health

```bash
# Check Lambda invocation
aws lambda invoke \
  --function-name market-data-daily-update \
  --payload '{"health_check": true}' \
  response.json
```

## Troubleshooting

### High Failure Rate

1. Check yfinance rate limits
2. Verify database connectivity
3. Review individual ticker errors in logs

### Long Duration

1. Increase Lambda memory allocation
2. Reduce chunk size
3. Check database connection pooling

### Missing Data

1. Verify ticker is active in database
2. Check if ticker exists on Yahoo Finance
3. Review transformation errors in logs
