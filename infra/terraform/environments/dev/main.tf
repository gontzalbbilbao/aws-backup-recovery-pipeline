terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

resource "aws_dynamodb_table" "pipeline_runs" {
  name         = var.runs_table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "run_id"

  attribute {
    name = "run_id"
    type = "S"
  }

  tags = var.tags
}

module "s3_data_lake" {
  source      = "../../modules/s3-data-lake"
  name_prefix = var.name_prefix
  tags        = var.tags
}

module "iam" {
  source             = "../../modules/iam"
  name_prefix        = var.name_prefix
  raw_bucket_arn     = "arn:aws:s3:::${module.s3_data_lake.raw_bucket_name}"
  curated_bucket_arn = "arn:aws:s3:::${module.s3_data_lake.curated_bucket_name}"
  runs_table_arn     = aws_dynamodb_table.pipeline_runs.arn
  glue_database_arn  = module.glue_athena.glue_database_arn
  tags               = var.tags
}

module "lambda_control_plane" {
  source                       = "../../modules/lambda-control-plane"
  name_prefix                  = var.name_prefix
  lambda_role_arn              = module.iam.lambda_role_arn
  glue_catalog_lambda_role_arn = module.iam.glue_catalog_lambda_role_arn
  artifact_path                = var.lambda_artifact_path
  runs_table_name              = var.runs_table_name
  curated_bucket_name          = module.s3_data_lake.curated_bucket_name
  glue_database_name           = module.glue_athena.glue_database_name
  tags                         = var.tags
}

module "ecs_transformer" {
  source                 = "../../modules/ecs-transformer"
  name_prefix            = var.name_prefix
  ecs_task_role_arn      = module.iam.ecs_task_role_arn
  ecs_execution_role_arn = module.iam.ecs_execution_role_arn
  container_image        = var.transformer_container_image
  private_subnet_ids     = var.private_subnet_ids
  vpc_id                 = var.vpc_id
  output_bucket          = module.s3_data_lake.curated_bucket_name
  transformer_version    = var.transformer_version
  tags                   = var.tags
}

module "glue_athena" {
  source                     = "../../modules/glue-athena"
  name_prefix                = var.name_prefix
  curated_bucket_name        = module.s3_data_lake.curated_bucket_name
  curated_bucket_arn         = "arn:aws:s3:::${module.s3_data_lake.curated_bucket_name}"
  athena_results_bucket_name = module.s3_data_lake.athena_results_bucket_name
  tags                       = var.tags
}

data "aws_iam_policy_document" "step_functions_execution" {
  statement {
    actions = ["lambda:InvokeFunction"]
    resources = [
      module.lambda_control_plane.validate_lambda_arn,
      module.lambda_control_plane.finalize_lambda_arn,
      module.lambda_control_plane.register_glue_catalog_lambda_arn
    ]
  }

  statement {
    actions = [
      "ecs:RunTask",
      "ecs:StopTask",
      "ecs:DescribeTasks"
    ]
    resources = [module.ecs_transformer.ecs_task_definition_arn]
  }

  statement {
    actions = ["iam:PassRole"]
    resources = [
      module.iam.ecs_task_role_arn,
      module.iam.ecs_execution_role_arn
    ]
  }

  statement {
    actions = [
      "events:PutTargets",
      "events:PutRule",
      "events:DescribeRule"
    ]
    resources = [
      "arn:aws:events:${var.aws_region}:*:rule/StepFunctionsGetEventsForECSTaskRule"
    ]
  }
}

resource "aws_iam_role_policy" "step_functions_execution" {
  name   = "${var.name_prefix}-sfn-execution"
  role   = module.iam.step_functions_role_name
  policy = data.aws_iam_policy_document.step_functions_execution.json
}

module "step_functions" {
  source                   = "../../modules/step-functions"
  name_prefix              = var.name_prefix
  step_functions_role_arn  = module.iam.step_functions_role_arn
  definition_template_path = "${path.module}/../../../state-machines/backup-processing.asl.json.tftpl"
  definition_vars = {
    validate_lambda_arn              = module.lambda_control_plane.validate_lambda_arn
    finalize_lambda_arn              = module.lambda_control_plane.finalize_lambda_arn
    register_glue_catalog_lambda_arn = module.lambda_control_plane.register_glue_catalog_lambda_arn
    ecs_cluster_arn                  = module.ecs_transformer.ecs_cluster_arn
    ecs_task_definition_arn          = module.ecs_transformer.ecs_task_definition_arn
    ecs_security_group_ids           = jsonencode(module.ecs_transformer.ecs_security_group_ids)
    private_subnet_ids               = jsonencode(var.private_subnet_ids)
    container_name                   = module.ecs_transformer.container_name
  }
  tags = var.tags
}
