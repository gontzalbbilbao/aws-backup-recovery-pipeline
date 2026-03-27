# RDS Backup Analytics Design

## Problema

Consultar o recuperar datos desde backups MySQL historicos suele obligar a restaurar dumps en local, repetir pasos manuales y depender del entorno de un developer para una necesidad puntual.

## Objetivo del proyecto

Convertir backups comprimidos `.sql.gz` ya almacenados en S3 en un flujo repetible que permita:

- consultar tablas historicas desde Athena
- comparar distintas fechas de backup
- preparar recuperaciones manuales sin restaurar el dump completo

## Flujo final

```text
backup .sql.gz
  -> S3 raw
  -> Step Functions
  -> Lambda validate_and_register
  -> ECS Fargate backup-transformer
  -> Lambda register_glue_catalog
  -> Lambda finalize_run
  -> Glue Data Catalog
  -> Athena
```

## Componentes principales

### Control plane

- `validate_and_register`
- `register_glue_catalog`
- `finalize_run`

### Data plane

- `backup-transformer` en ECS Fargate
- `S3 raw`
- `S3 curated`

### Query layer

- `Glue Data Catalog`
- `Athena`

## Decisiones clave

### Usar los backups ya existentes

El proyecto aprovecha backups ya almacenados en la infraestructura. Eso reduce friccion y convierte una necesidad recurrente en un flujo reusable.

### No restaurar en local

La restauracion local deja de ser el camino principal. El sistema se orienta a consulta y recuperacion puntual.

### Materializar `Parquet`

El dump SQL no es un formato de consulta; `Parquet` si lo es.

### Catalogacion explicita

El catalogo final se resuelve por API desde `register_glue_catalog`, no con Glue Crawler como camino principal.

Esto implica:

- una tabla Glue por entidad de negocio
- particiones por `tenant` y `backup_date`
- compatibilidad de esquema por union de columnas
- `NULL` para columnas ausentes en backups concretos

## Contrato basico

### Input

```json
{
  "s3_input_uri": "s3://company-data-raw/mysql-dumps/tenant=tenant-a/backup_date=2026-03-24/tenant-a-202603240300.sql.gz",
  "tenant": "tenant-a",
  "backup_date": "2026-03-24",
  "table_include_list": ["employees"],
  "force_reprocess": false,
  "requested_by": "developer@example.com"
}
```

### Output principal

```text
s3://company-data-curated/mysql-backup-lake/table_name=<table>/tenant=<tenant>/backup_date=<YYYY-MM-DD>/run_id=<run_id>/part-0000.snappy.parquet
```

## Validacion conseguida

- ejecucion real en AWS
- `Parquet` generado correctamente
- `manifest.json` generado correctamente
- tabla Glue creada por entidad de negocio
- consultas validadas en Athena

## Limitaciones del MVP

- parser SQL conservador
- tipado aun orientado a robustez, no a precision maxima
- recuperacion final manual

## Documentos relacionados

- [RDS Backup Analytics Architecture](../architecture/rds-backup-analytics-architecture.md)
- [Runbook](../runbooks/mysql-backup-recovery-pipeline.md)


