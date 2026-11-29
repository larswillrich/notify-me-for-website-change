output "lambda_function_name" {
  description = "Name of the deployed Lambda function."
  value       = aws_lambda_function.cronJob.function_name
}

output "lambda_function_arn" {
  description = "ARN of the deployed Lambda function."
  value       = aws_lambda_function.cronJob.arn
}

output "schedule_rule_name" {
  description = "Name of the CloudWatch rule that triggers the check."
  value       = aws_cloudwatch_event_rule.every_one_minute.name
}

output "log_group_name" {
  description = "CloudWatch log group that receives the Lambda logs."
  value       = aws_cloudwatch_log_group.example.name
}
