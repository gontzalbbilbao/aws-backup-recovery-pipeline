# AWS dev ECS and Glue components

## Objetivo

Registrar los componentes manuales de ECS y Glue creados en el entorno `dev`.

## ECS Cluster

Nombre:

```text
rds-backup-analytics-dev-cluster
```

Responsabilidad:

- contenedor logico donde se ejecutaran las tareas Fargate del pipeline

## ECS Task Definition

Family:

```text
rds-backup-analytics-dev-backup-transformer
```

Revision actual:

```text
:2
```

Contenedor:

- nombre: `backup-transformer`
- imagen:

```text
123456789012.dkr.ecr.eu-west-1.amazonaws.com/rds-backup-analytics-dev/backup-transformer:0.2.0
```

Task role:

- `rds-backup-analytics-dev-ecs-task-role`

Execution role:

- `rds-backup-analytics-dev-ecs-execution-role`

## Variables de entorno del contenedor

- `ERRORS_PREFIX = mysql-backup-errors`
- `OUTPUT_BUCKET = rds-backup-analytics-dev-curated`
- `TRANSFORMER_VERSION = 0.2.0`

## Logging

- log driver: `awslogs`
- log group: `/ecs/rds-backup-analytics-dev-backup-transformer`
- region: `eu-west-1`
- stream prefix: `ecs`

## Catalogacion Glue explicita

Lambda principal:

```text
rds-backup-analytics-dev-register-glue-catalog
```

Rol:

- `rds-backup-analytics-dev-glue-catalog-role`

Base de datos destino:

- `mysql_backup_lake`

Funcion:

- crear o actualizar tablas Glue por entidad de negocio
- registrar particiones por `tenant` y `backup_date`

## Glue Crawler

Nombre:

```text
rds-backup-analytics-dev-crawler
```

Rol:

- `rds-backup-analytics-dev-glue-crawler-role`

Database destino:

- `mysql_backup_lake`

S3 target:

```text
s3://rds-backup-analytics-dev-curated/mysql-backup-lake/
```

## Nota operativa

El crawler deja de ser el mecanismo principal de catalogacion. La validacion real ya se ha cerrado con catalogacion explicita por Lambda y consultas correctas en Athena.




