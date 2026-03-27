variable "name_prefix" {
  type = string
}

variable "raw_bucket_arn" {
  type = string
}

variable "curated_bucket_arn" {
  type = string
}

variable "runs_table_arn" {
  type = string
}

variable "glue_database_arn" {
  type = string
}

variable "tags" {
  type    = map(string)
  default = {}
}
