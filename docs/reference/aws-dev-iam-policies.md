# AWS dev IAM policies

## Objetivo

Explicar las politicas creadas manualmente en `dev` para que no queden como permisos opacos dificiles de mantener.

## Policies

### `rds-backup-analytics-dev-lambda-inline`

Uso:

- acceso del control-plane a S3 y DynamoDB

Permite:

- leer `rds-backup-analytics-dev-raw`
- leer y escribir `rds-backup-analytics-dev-curated`
- `PutItem`, `UpdateItem`, `GetItem` en `mysql-backup-pipeline-runs`

### `rds-backup-analytics-dev-ecs-task-inline`

Uso:

- acceso del transformador a los buckets del pipeline

Permite:

- leer `rds-backup-analytics-dev-raw`
- leer y escribir `rds-backup-analytics-dev-curated`

### `rds-backup-analytics-dev-glue-inline`

Uso:

- lectura del bucket curated por parte del crawler

Permite:

- `s3:GetObject`
- `s3:ListBucket`

Sobre `rds-backup-analytics-dev-curated`

### `rds-backup-analytics-dev-step-functions-inline`

Uso:

- permisos de orquestacion para la state machine

Permite:

- `lambda:InvokeFunction`
- `ecs:RunTask`, `ecs:StopTask`, `ecs:DescribeTasks`
- `iam:PassRole` sobre los dos roles ECS
- invocar `register_glue_catalog`
- permisos EventBridge para `ecs:runTask.sync`

### `rds-backup-analytics-dev-glue-catalog-inline`

Uso:

- acceso de la Lambda de catalogacion a S3 curated y Glue Data Catalog

Permite:

- leer `rds-backup-analytics-dev-curated`
- `glue:GetDatabase`
- `glue:GetTable`
- `glue:CreateTable`
- `glue:UpdateTable`
- `glue:GetPartition`
- `glue:GetPartitions`
- `glue:BatchCreatePartition`
- `glue:UpdatePartition`

## Recomendacion

Si en la validacion real aparece algun permiso faltante, documentar:

- que accion fallo
- en que servicio
- en que rol o policy hubo que corregirlo

Eso sera muy util para la fase final de Terraform.




