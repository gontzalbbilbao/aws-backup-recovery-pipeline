variable "name_prefix" {
  type = string
}

variable "lambda_role_arn" {
  type = string
}

variable "glue_catalog_lambda_role_arn" {
  type = string
}

variable "artifact_path" {
  type = string
}

variable "runs_table_name" {
  type = string
}

variable "curated_bucket_name" {
  type = string
}

variable "glue_database_name" {
  type = string
}

variable "tags" {
  type    = map(string)
  default = {}
}
