variable "name_prefix" {
  type = string
}

variable "curated_bucket_name" {
  type = string
}

variable "curated_bucket_arn" {
  type = string
}

variable "athena_results_bucket_name" {
  type = string
}

variable "tags" {
  type    = map(string)
  default = {}
}
