resource "aws_lambda_function" "validate" {
  function_name    = "${var.name_prefix}-validate-and-register"
  role             = var.lambda_role_arn
  runtime          = "python3.12"
  handler          = "handler.validate_and_register"
  filename         = var.artifact_path
  source_code_hash = filebase64sha256(var.artifact_path)
  timeout          = 60

  environment {
    variables = {
      RUNS_TABLE_NAME = var.runs_table_name
    }
  }

  tags = var.tags
}

resource "aws_lambda_function" "finalize" {
  function_name    = "${var.name_prefix}-finalize-run"
  role             = var.lambda_role_arn
  runtime          = "python3.12"
  handler          = "handler.finalize_run"
  filename         = var.artifact_path
  source_code_hash = filebase64sha256(var.artifact_path)
  timeout          = 60

  environment {
    variables = {
      RUNS_TABLE_NAME = var.runs_table_name
    }
  }

  tags = var.tags
}

resource "aws_lambda_function" "register_glue_catalog" {
  function_name    = "${var.name_prefix}-register-glue-catalog"
  role             = var.glue_catalog_lambda_role_arn
  runtime          = "python3.12"
  handler          = "catalog.register_glue_catalog"
  filename         = var.artifact_path
  source_code_hash = filebase64sha256(var.artifact_path)
  timeout          = 60

  environment {
    variables = {
      CURATED_BUCKET_NAME = var.curated_bucket_name
      GLUE_DATABASE_NAME  = var.glue_database_name
    }
  }

  tags = var.tags
}
