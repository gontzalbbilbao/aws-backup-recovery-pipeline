output "validate_lambda_arn" {
  value = aws_lambda_function.validate.arn
}

output "finalize_lambda_arn" {
  value = aws_lambda_function.finalize.arn
}

output "register_glue_catalog_lambda_arn" {
  value = aws_lambda_function.register_glue_catalog.arn
}
