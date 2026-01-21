provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "market-data-pipeline"
      ManagedBy   = "terraform"
      Environment = var.environment
    }
  }
}

data "aws_caller_identity" "current" {}

locals {
  account_id  = data.aws_caller_identity.current.account_id
  caller_arn  = data.aws_caller_identity.current.arn
  caller_user = split(":", local.caller_arn)[5]
}

resource "aws_lambda_function" "daily_update" {
  function_name    = "${var.project_name}-daily-update"
  description      = "Daily market data update for US and AU stocks, ETFs, and commodities"
  runtime          = "python3.11"
  handler          = "handler.handler"
  filename         = var.lambda_zip_path
  source_code_hash = filebase64sha256(var.lambda_zip_path)
  memory_size      = var.lambda_memory_size
  timeout          = var.lambda_timeout
  role             = aws_iam_role.lambda_exec.arn

  environment {
    variables = {
      DATABASE_URL       = var.database_url
      GMAIL_ADDRESS      = var.gmail_address
      GMAIL_APP_PASSWORD = var.gmail_app_password
      ALERT_EMAIL        = var.alert_email
      LOG_LEVEL          = var.log_level
      CHUNK_SIZE         = var.chunk_size
      MAX_RETRIES        = var.max_retries
    }
  }

  vpc_config {
    subnet_ids         = var.vpc_subnet_ids
    security_group_ids = var.vpc_security_group_ids
  }

  lifecycle {
    ignore_changes = [last_modified]
  }
}

resource "aws_lambda_function" "backfill" {
  function_name    = "${var.project_name}-backfill"
  description      = "Historical market data backfill orchestrator"
  runtime          = "python3.11"
  handler          = "handler.handler"
  filename         = var.lambda_zip_path
  source_code_hash = filebase64sha256(var.lambda_zip_path)
  memory_size      = var.lambda_memory_size
  timeout          = var.lambda_timeout
  role             = aws_iam_role.lambda_exec.arn

  environment {
    variables = {
      DATABASE_URL       = var.database_url
      GMAIL_ADDRESS      = var.gmail_address
      GMAIL_APP_PASSWORD = var.gmail_app_password
      ALERT_EMAIL        = var.alert_email
      LOG_LEVEL          = var.log_level
      MAX_RETRIES        = var.max_retries
    }
  }

  vpc_config {
    subnet_ids         = var.vpc_subnet_ids
    security_group_ids = var.vpc_security_group_ids
  }

  lifecycle {
    ignore_changes = [last_modified]
  }
}

resource "aws_iam_role" "lambda_exec" {
  name = "${var.project_name}-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_policy" "lambda_logs" {
  name = "${var.project_name}-lambda-logs"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents",
          "logs:DescribeLogStreams"
        ]
        Effect   = "Allow"
        Resource = "arn:aws:logs:${var.aws_region}:${local.account_id}:log-group:/aws/lambda/${var.project_name}-*"
      }
    ]
  })
}

resource "aws_iam_policy" "lambda_vpc" {
  count = length(var.vpc_subnet_ids) > 0 ? 1 : 0
  name  = "${var.project_name}-lambda-vpc"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = [
          "ec2:DescribeNetworkInterfaces",
          "ec2:CreateNetworkInterface",
          "ec2:DeleteNetworkInterface"
        ]
        Effect   = "Allow"
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda_exec.name
  policy_arn = aws_iam_policy.lambda_logs.arn
}

resource "aws_iam_role_policy_attachment" "lambda_vpc" {
  count      = length(var.vpc_subnet_ids) > 0 ? 1 : 0
  role       = aws_iam_role.lambda_exec.name
  policy_arn = aws_iam_policy.lambda_vpc[0].arn
}

resource "aws_cloudwatch_event_rule" "daily_schedule" {
  name                = "${var.project_name}-daily-schedule"
  description         = "Triggers daily market data update at 4:00 AM UTC"
  schedule_expression = "cron(0 4 * * ? *)"
}

resource "aws_cloudwatch_event_target" "daily_update" {
  rule = aws_cloudwatch_event_rule.daily_schedule.name
  arn  = aws_lambda_function.daily_update.arn
  input = jsonencode({
    job_type = "daily_update"
    date     = formatdate("YYYY-MM-DD", timestamp())
  })
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.daily_update.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.daily_schedule.arn
}

resource "aws_cloudwatch_log_group" "daily_update" {
  name              = "/aws/lambda/${var.project_name}-daily-update"
  retention_in_days = 30
}

resource "aws_cloudwatch_log_group" "backfill" {
  name              = "/aws/lambda/${var.project_name}-backfill"
  retention_in_days = 90
}
