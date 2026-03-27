# AWS dev resource inventory

## Objetivo

Registrar en un unico punto los recursos manuales creados y validados en AWS para el entorno `dev`.

## Region

- `eu-west-1`

## Cuenta AWS

- `123456789012`

## S3

### Raw

- `rds-backup-analytics-dev-raw`

Uso:

- almacenar dumps `.sql.gz` de entrada

### Curated

- `rds-backup-analytics-dev-curated`

Uso:

- salida Parquet
- manifests
- errores

### Athena results

- `rds-backup-analytics-dev-athena-results`

Uso:

- resultados de consultas Athena

## DynamoDB

- `mysql-backup-pipeline-runs`

Uso:

- registrar `run_id`, estado y metadatos del pipeline

## Glue

### Database

- `mysql_backup_lake`

### Catalogacion principal

- Lambda `rds-backup-analytics-dev-register-glue-catalog`
- base de datos `mysql_backup_lake`

### Crawler

- `rds-backup-analytics-dev-crawler`

Estado:

- mantenido solo como recurso auxiliar, fuera del camino principal

## ECR

Repositorio:

```text
123456789012.dkr.ecr.eu-west-1.amazonaws.com/rds-backup-analytics-dev/backup-transformer
```

Imagen publicada:

- tag: `0.2.0`
- digest: pendiente de registrar en la documentacion final del despliegue manual

## Lambda

### `rds-backup-analytics-dev-validate-and-register`

Handler:

```text
handler.validate_and_register
```

Rol:

- `rds-backup-analytics-dev-lambda-role`

### `rds-backup-analytics-dev-finalize-run`

Handler:

```text
handler.finalize_run
```

Rol:

- `rds-backup-analytics-dev-lambda-role`

### `rds-backup-analytics-dev-register-glue-catalog`

Handler:

```text
catalog.register_glue_catalog
```

Rol:

- `rds-backup-analytics-dev-glue-catalog-role`

## ECS

### Cluster

- `rds-backup-analytics-dev-cluster`

### Task definition family

- `rds-backup-analytics-dev-backup-transformer`

Revision actual:

- `:2`

### Container name

- `backup-transformer`

### Task role

- `rds-backup-analytics-dev-ecs-task-role`

### Execution role

- `rds-backup-analytics-dev-ecs-execution-role`

## IAM

### Lambda role

- `rds-backup-analytics-dev-lambda-role`

### ECS task role

- `rds-backup-analytics-dev-ecs-task-role`

### ECS execution role

- `rds-backup-analytics-dev-ecs-execution-role`

### Glue crawler role

- `rds-backup-analytics-dev-glue-crawler-role`

### Glue catalog lambda role

- `rds-backup-analytics-dev-glue-catalog-role`

### Step Functions role

- `rds-backup-analytics-dev-step-functions-role`

## Backup de referencia para validacion

Origen actual:

```text
s3://company-prod-rds-backups/tenant-a/tenant-a-202603250300.sql.gz
```

Destino objetivo en `raw` para la validacion:

```text
s3://rds-backup-analytics-dev-raw/mysql-dumps/tenant=tenant-a/backup_date=2026-03-25/tenant-a-202603250300.sql.gz
```

## Validacion real conseguida

- state machine validada en AWS
- transformador ejecutado en ECS/Fargate sobre un dump real
- tabla `mysql_backup_lake.employees` creada correctamente en Glue
- particiones por `tenant` y `backup_date` registradas
- consultas basicas en Athena validadas

## Uso de este inventario

Este documento actua como fuente de verdad manual del entorno `dev` mientras la infraestructura todavia no se despliega desde Terraform.




