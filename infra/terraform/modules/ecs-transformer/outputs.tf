output "ecs_cluster_arn" {
  value = aws_ecs_cluster.this.arn
}

output "ecs_task_definition_arn" {
  value = aws_ecs_task_definition.this.arn
}

output "ecs_security_group_ids" {
  value = [aws_security_group.ecs.id]
}

output "container_name" {
  value = "backup-transformer"
}
