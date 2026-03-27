resource "aws_glue_catalog_database" "this" {
  name = "mysql_backup_lake"
}

resource "aws_athena_workgroup" "this" {
  name = "${var.name_prefix}-athena"

  configuration {
    enforce_workgroup_configuration = true

    result_configuration {
      output_location = "s3://${var.athena_results_bucket_name}/athena-results/"

      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }
  }

  tags = var.tags
}
