variable "name_prefix" {
  type = string
}

variable "step_functions_role_arn" {
  type = string
}

variable "definition_template_path" {
  type = string
}

variable "definition_vars" {
  type = map(any)
}

variable "tags" {
  type    = map(string)
  default = {}
}
