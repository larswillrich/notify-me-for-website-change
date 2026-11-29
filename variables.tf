variable "aws_region" {
  description = "AWS region for the Lambda function, the CloudWatch rule and the log group."
  type        = string
  default     = "eu-central-1"
}

variable "function_name" {
  description = "Name of the Lambda function. The log group is derived from it (/aws/lambda/<name>)."
  type        = string
  default     = "lambda_function_name"
}

variable "schedule_expression" {
  description = "CloudWatch schedule for the check, e.g. rate(2 hours) or cron(0 8 * * ? *)."
  type        = string
  default     = "rate(2 hours)"

  validation {
    condition     = can(regex("^(rate\\(\\d+ (minute|minutes|hour|hours|day|days)\\)|cron\\(.+\\))$", var.schedule_expression))
    error_message = "schedule_expression must look like rate(<n> minutes|hours|days) or cron(...)."
  }
}

variable "lambda_timeout_seconds" {
  description = "Lambda timeout in seconds. Must cover all URL checks (30 s HTTP timeout per URL)."
  type        = number
  default     = 120

  validation {
    condition     = var.lambda_timeout_seconds >= 1 && var.lambda_timeout_seconds <= 900
    error_message = "lambda_timeout_seconds must be between 1 and 900 (Lambda limit)."
  }
}

variable "log_retention_days" {
  description = "How many days the Lambda logs are kept in CloudWatch."
  type        = number
  default     = 1
}
