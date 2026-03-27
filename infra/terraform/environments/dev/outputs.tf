output "raw_bucket_name" {
  value = module.s3_data_lake.raw_bucket_name
}

output "curated_bucket_name" {
  value = module.s3_data_lake.curated_bucket_name
}

output "state_machine_arn" {
  value = module.step_functions.state_machine_arn
}

output "athena_workgroup_name" {
  value = module.glue_athena.athena_workgroup_name
}
