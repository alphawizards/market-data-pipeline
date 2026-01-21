variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "production"
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "market-data"
}

variable "lambda_zip_path" {
  description = "Path to Lambda deployment zip file"
  type        = string
  default     = "lambda/function.zip"
}

variable "lambda_memory_size" {
  description = "Lambda memory allocation in MB"
  type        = number
  default     = 2048
}

variable "lambda_timeout" {
  description = "Lambda timeout in seconds"
  type        = number
  default     = 900
}

variable "database_url" {
  description = "Neon PostgreSQL connection string"
  type        = string
  sensitive   = true
}

variable "gmail_address" {
  description = "Gmail address for sending alerts"
  type        = string
  sensitive   = true
}

variable "gmail_app_password" {
  description = "Gmail App Password for SMTP authentication"
  type        = string
  sensitive   = true
}

variable "alert_email" {
  description = "Email address to receive alerts"
  type        = string
  sensitive   = true
}

variable "log_level" {
  description = "Logging level (DEBUG, INFO, WARNING, ERROR)"
  type        = string
  default     = "INFO"
}

variable "chunk_size" {
  description = "Number of tickers to process per Lambda invocation"
  type        = number
  default     = 500
}

variable "max_retries" {
  description = "Maximum number of retry attempts for failed operations"
  type        = number
  default     = 3
}

variable "vpc_subnet_ids" {
  description = "VPC subnet IDs for Lambda (empty for no VPC)"
  type        = list(string)
  default     = []
}

variable "vpc_security_group_ids" {
  description = "VPC security group IDs for Lambda (empty for no VPC)"
  type        = list(string)
  default     = []
}
