# Lambda Deployment Guide

This guide walks you through deploying the market data pipeline to AWS Lambda.

## Prerequisites

- ✅ AWS Account with CLI configured
- ✅ Terraform installed (v1.0+)
- ✅ Docker Desktop running (for building Lambda package)
- ✅ Python 3.11+
- ✅ Neon PostgreSQL database (already set up)

## Step 1: Build Lambda Package

The Lambda deployment package includes all dependencies and source code. **Docker is required** to ensure Linux-compatible binary wheels (pydantic_core, numpy, etc.) are included.

### Option A: Using PowerShell (Windows) - Recommended
```powershell
.\build-lambda-docker.ps1
```

### Option B: Using Bash (Linux/Mac)
```bash
chmod +x build_lambda.sh
./build_lambda.sh
```

Both scripts use Docker to build inside `public.ecr.aws/sam/build-python3.11` which ensures all native Python modules are compiled for Linux x86_64 (the Lambda runtime).

**Output**: `lambda/function.zip` (should be ~90MB)

**Note**: The first build may take longer as Docker pulls the SAM build image.

## Step 2: Configure Terraform Variables

Edit `terraform/terraform.tfvars` with your actual credentials:

```hcl
# Database Configuration
database_url = "postgresql://user:pass@your-neon-host/dbname?sslmode=require"

# Gmail Configuration (for alerts)
gmail_address      = "your-email@gmail.com"
gmail_app_password = "your-16-char-app-password"  # Get from https://myaccount.google.com/apppasswords
alert_email        = "your-email@gmail.com"

# AWS Configuration
aws_region = "us-east-1"

# Lambda Configuration (defaults are fine)
lambda_memory_size = 2048  # MB
lambda_timeout     = 900   # 15 minutes
chunk_size         = 500
max_retries        = 3
```

## Step 3: Configure AWS Credentials

Ensure your AWS credentials are configured:

```bash
# Option 1: Using AWS CLI
aws configure

# Option 2: Environment variables
export AWS_ACCESS_KEY_ID="your-key"
export AWS_SECRET_ACCESS_KEY="your-secret"
export AWS_REGION="us-east-1"

# Option 3: AWS credential file
# ~/.aws/credentials
[default]
aws_access_key_id = your-key
aws_secret_access_key = your-secret
```

## Step 4: Deploy with Terraform

```bash
cd terraform

# Initialize Terraform
terraform init

# Preview changes
terraform plan

# Deploy to AWS
terraform apply
```

Type `yes` when prompted to confirm deployment.

## Step 5: Verify Deployment

### Check Lambda Function
```bash
aws lambda list-functions --query 'Functions[?starts_with(FunctionName, `market-data`)].FunctionName'
```

### View CloudWatch Logs
```bash
aws logs tail /aws/lambda/market-data-daily-update --follow
```

### Test Manual Invocation
```bash
# Test daily update
aws lambda invoke \
  --function-name market-data-daily-update \
  --payload '{"job_type":"daily_update"}' \
  response.json

cat response.json
```

## Step 6: Load Initial Tickers

Before the pipeline can collect data, populate the assets table:

```bash
# From project root
python scripts/initial_ticker_load.py
```

This will insert all tickers from `src/data/ticker_lists/tickers.py` into the database.

## Step 7: Run Initial Backfill (Optional)

To download all historical data:

```bash
# Invoke backfill Lambda
aws lambda invoke \
  --function-name market-data-backfill \
  --payload '{"job_type":"backfill","start_year":1985}' \
  backfill_response.json

cat backfill_response.json
```

**Note**: Backfilling 170+ tickers with decades of data takes several hours and uses significant Lambda time. Consider running this during off-peak hours.

## Automated Daily Updates

The pipeline is automatically triggered daily at 4:00 AM UTC via EventBridge.

Check the schedule:
```bash
aws events list-rules --query 'Rules[?starts_with(Name, `market-data`)].{Name:Name,Schedule:ScheduleExpression,State:State}'
```

## Monitoring

### View Recent Logs
```bash
aws logs tail /aws/lambda/market-data-daily-update --since 1h
```

### Check ETL Job Status
```bash
# Connect to Neon database
psql "your-neon-connection-string"

# Query recent jobs
SELECT job_type, status, records_processed, records_inserted, records_failed, start_time
FROM etl_jobs
ORDER BY start_time DESC
LIMIT 10;
```

### CloudWatch Metrics
```bash
aws cloudwatch get-metric-statistics \
  --namespace AWS/Lambda \
  --metric-name Invocations \
  --dimensions Name=FunctionName,Value=market-data-daily-update \
  --start-time $(date -u -d '7 days ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 86400 \
  --statistics Sum
```

## Troubleshooting

### Package Size Too Large (>50MB)

If the package exceeds 50MB, you have two options:

**Option 1: Upload to S3**
```bash
# Create S3 bucket
aws s3 mb s3://your-lambda-packages

# Upload package
aws s3 cp lambda/function.zip s3://your-lambda-packages/market-data/function.zip

# Update terraform/main.tf to use S3:
# s3_bucket = "your-lambda-packages"
# s3_key    = "market-data/function.zip"
```

**Option 2: Use Lambda Layers** (Recommended for production)

Create a separate layer for heavy dependencies (pandas, numpy, yfinance):
```bash
# Create layer directory
mkdir -p lambda_layer/python

# Install heavy dependencies
pip install pandas numpy yfinance -t lambda_layer/python

# Zip layer
cd lambda_layer
zip -r ../lambda/layer.zip python/

# Create layer
aws lambda publish-layer-version \
  --layer-name market-data-dependencies \
  --zip-file fileb://../lambda/layer.zip \
  --compatible-runtimes python3.11
```

### Database Connection Issues

1. Verify Neon database is accessible:
   ```bash
   python test_neon_connection.py
   ```

2. Check Lambda environment variables:
   ```bash
   aws lambda get-function-configuration \
     --function-name market-data-daily-update \
     --query 'Environment.Variables'
   ```

3. Ensure `DATABASE_URL` includes `?sslmode=require`

### Gmail Alerts Not Working

1. Verify Gmail app password is correct (16 characters, no spaces)
2. Check app password at https://myaccount.google.com/apppasswords
3. Test email from Lambda CloudWatch logs

### Lambda Timeout

If processing takes too long:
- Increase timeout in `terraform/variables.tf` (max 15 minutes = 900 seconds)
- Reduce `chunk_size` to process fewer tickers per invocation
- Consider breaking into multiple Lambda invocations

## Cost Estimation

With free tier:

| Service | Free Tier | Expected Usage | Cost |
|---------|-----------|----------------|------|
| Lambda Requests | 1M/month | ~400/month (daily + backfill) | $0 |
| Lambda Duration | 400,000 GB-seconds | ~10,000 GB-seconds | $0 |
| EventBridge | Unlimited | 30/month | $0 |
| CloudWatch Logs | 5GB ingestion | <1GB/month | $0 |
| Neon Database | 10GB storage | ~5GB | $0 |
| **Total** | | | **$0/month** |

After free tier expires (~12 months):
- Lambda: ~$0.50/month
- CloudWatch Logs: ~$0.50/month
- Neon: $0 (free tier persists)
- **Total: ~$1/month**

## Updating the Lambda

To deploy code changes:

```powershell
# Windows
.\build-lambda-docker.ps1
cd terraform
terraform apply
```

```bash
# Linux/Mac
./build_lambda.sh
cd terraform
terraform apply
```

Terraform will detect the changed ZIP file and update the Lambda function.

## Cleanup

To remove all AWS resources:

```bash
cd terraform
terraform destroy
```

Type `yes` when prompted. This will delete:
- Lambda functions
- IAM roles and policies
- CloudWatch log groups
- EventBridge schedules

**Note**: This does NOT delete your Neon database or its data.
