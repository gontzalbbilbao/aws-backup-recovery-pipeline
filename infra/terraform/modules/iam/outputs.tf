output "lambda_role_arn" {
  value = aws_iam_role.lambda_role.arn
}

output "ecs_task_role_arn" {
  value = aws_iam_role.ecs_task_role.arn
}

output "ecs_execution_role_arn" {
  value = aws_iam_role.ecs_execution_role.arn
}

output "step_functions_role_arn" {
  value = aws_iam_role.step_functions_role.arn
}

output "step_functions_role_name" {
  value = aws_iam_role.step_functions_role.name
}

output "glue_catalog_lambda_role_arn" {
  value = aws_iam_role.glue_catalog_lambda_role.arn
}
