# AWS dev resource naming

## Objetivo

Dejar fijado el naming real usado en la validacion manual del entorno `dev` en AWS.

## Region

- `eu-west-1`

## Buckets S3

- `rds-backup-analytics-dev-raw`
- `rds-backup-analytics-dev-curated`
- `rds-backup-analytics-dev-athena-results`

## DynamoDB

- `mysql-backup-pipeline-runs`

## Glue

- `mysql_backup_lake`

## Convencion

Patron base:

```text
rds-backup-analytics-<env>-<purpose>
```

Motivo:

- refleja el origen del dato
- refleja el uso analitico del proyecto
- mantiene separacion clara por entorno y proposito




