resource "aws_sfn_state_machine" "this" {
  name       = "${var.name_prefix}-mysql-backup-processing"
  role_arn   = var.step_functions_role_arn
  definition = templatefile(var.definition_template_path, var.definition_vars)
  tags       = var.tags
}
