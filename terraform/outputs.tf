output "lambda_function_arns" {
  description = "ARNs of deployed Lambda functions"
  value = {
    daily_update = aws_lambda_function.daily_update.arn
    backfill     = aws_lambda_function.backfill.arn
  }
}

output "lambda_function_names" {
  description = "Names of deployed Lambda functions"
  value = {
    daily_update = aws_lambda_function.daily_update.function_name
    backfill     = aws_lambda_function.backfill.function_name
  }
}

output "event_rule_arn" {
  description = "ARN of the EventBridge rule for daily updates"
  value       = aws_cloudwatch_event_rule.daily_schedule.arn
}

output "iam_role_arn" {
  description = "ARN of the Lambda execution role"
  value       = aws_iam_role.lambda_exec.arn
}

output "log_group_names" {
  description = "Names of CloudWatch log groups"
  value = {
    daily_update = aws_cloudwatch_log_group.daily_update.name
    backfill     = aws_cloudwatch_log_group.backfill.name
  }
}
