# Architecture Overview

## Caso de uso

El proyecto resuelve la consulta y recuperacion puntual de datos historicos desde backups MySQL comprimidos, sin restaurarlos en local.

## Flujo

```text
S3 raw (.sql.gz)
  -> Step Functions
  -> validate_and_register
  -> ECS Fargate backup-transformer
  -> register_glue_catalog
  -> finalize_run
  -> Glue
  -> Athena
```

## Componentes

### S3 raw

Conserva el dump original con naming estable por `tenant` y `backup_date`.

### Step Functions

Orquesta el flujo y mantiene la secuencia de validacion, transformacion, catalogacion y cierre.

### Lambda control plane

- valida la entrada
- genera `run_id`
- registra el catalogo Glue
- cierra la ejecucion

### ECS Fargate

Ejecuta el parseo y la transformacion del dump a `Parquet`.

### S3 curated

Guarda datasets listos para consulta, manifests y errores.

### Glue y Athena

Glue mantiene tablas y particiones; Athena consulta el resultado.

## Layout final

```text
s3://<curated-bucket>/mysql-backup-lake/table_name=<table>/tenant=<tenant>/backup_date=<YYYY-MM-DD>/run_id=<run_id>/part-0000.snappy.parquet
```

## Trade-offs

- parser propio MVP en vez de restauracion temporal a MySQL
- tipado conservador en favor de robustez
- recuperacion final manual en vez de automatica

## Documentos relacionados

- [RDS Backup Analytics Architecture](../architecture/rds-backup-analytics-architecture.md)
- [State Machine Guide](state-machine-guide.md)
- [Services Overview](services-overview.md)
