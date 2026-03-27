variable "aws_region" {
  type    = string
  default = "eu-west-1"
}

variable "name_prefix" {
  type    = string
  default = "rds-backup-analytics-dev"
}

variable "lambda_artifact_path" {
  type        = string
  description = "Path to the zipped Lambda artifact."
}

variable "transformer_container_image" {
  type        = string
  description = "ECR image URI for the backup transformer."
}

variable "transformer_version" {
  type        = string
  description = "Version string exposed to the transformer container."
  default     = "0.2.0"
}

variable "vpc_id" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "runs_table_name" {
  type    = string
  default = "mysql-backup-pipeline-runs"
}

variable "tags" {
  type    = map(string)
  default = {}
}
