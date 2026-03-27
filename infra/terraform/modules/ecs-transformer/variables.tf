variable "name_prefix" {
  type = string
}

variable "ecs_task_role_arn" {
  type = string
}

variable "ecs_execution_role_arn" {
  type = string
}

variable "container_image" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "vpc_id" {
  type = string
}

variable "output_bucket" {
  type = string
}

variable "transformer_version" {
  type = string
}

variable "tags" {
  type    = map(string)
  default = {}
}
