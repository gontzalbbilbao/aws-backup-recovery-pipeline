# Runbook: MySQL Backup Recovery Pipeline

## Proposito

Guiar a cualquier developer del equipo para consultar datos historicos desde un backup MySQL ya procesable por el pipeline, sin restaurarlo en local ni depender de conocimiento no documentado.

El flujo operativo recomendado es:

```text
backup local .sql.gz
  -> subida a S3 raw con el prefijo correcto
  -> ejecucion de Step Functions
  -> catalogacion explicita en Glue
  -> consulta en Athena
  -> export o preparacion de recuperacion manual si hace falta
```

## Cuando usar este flujo

Usa este pipeline cuando necesites:

- localizar registros antiguos concretos
- comparar datos entre backups
- revisar el estado historico de una tabla
- preparar una recuperacion manual o un insert correctivo

No lo uses si:

- necesitas restaurar toda la base para una aplicacion completa
- el dump tiene un formato exotico no soportado por el parser MVP

## Arquitectura resumida

- `Step Functions` coordina la ejecucion
- `validate_and_register` valida input y genera `run_id`
- `ECS Fargate` procesa el dump y genera `Parquet` + `manifest.json`
- `register_glue_catalog` crea o actualiza la tabla Glue y registra particiones
- `finalize_run` cierra la ejecucion
- `Athena` se usa para consultar los datos

## Prerequisitos

Antes de empezar, el developer debe tener:

- acceso AWS al entorno `dev`
- permisos para S3 raw, Step Functions, CloudWatch y Athena
- un backup en formato `.sql.gz`
- `tenant` y `backup_date` identificados correctamente

## Inputs requeridos

- `s3_input_uri`
- `tenant`
- `backup_date`

## Inputs opcionales

- `table_include_list`
- `force_reprocess`
- `requested_by`

## Camino principal: backup local a raw

### Paso 1. Localizar o descargar el backup

El pipeline espera un archivo:

```text
<nombre>.sql.gz
```

Ejemplo:

```text
C:\Users\<user>\Downloads\tenant-a-202603250300.sql.gz
```

## Paso 2. Elegir los metadatos operativos

Antes de subir el archivo, fija:

- `tenant`
- `backup_date`
- nombre del archivo

Ejemplo:

- `tenant = tenant-a`
- `backup_date = 2026-03-25`
- archivo = `tenant-a-202603250300.sql.gz`

## Paso 3. Subir el backup al bucket raw

### Ruta objetivo

```text
s3://rds-backup-analytics-dev-raw/mysql-dumps/tenant=<tenant>/backup_date=<YYYY-MM-DD>/<file>.sql.gz
```

### Ejemplo

```text
s3://rds-backup-analytics-dev-raw/mysql-dumps/tenant=tenant-a/backup_date=2026-03-25/tenant-a-202603250300.sql.gz
```

### AWS CLI recomendada

```bash
aws s3 cp \
  "C:\Users\<user>\Downloads\tenant-a-202603250300.sql.gz" \
  "s3://rds-backup-analytics-dev-raw/mysql-dumps/tenant=tenant-a/backup_date=2026-03-25/tenant-a-202603250300.sql.gz" \
  --region eu-west-1
```

### Por que asi

S3 no necesita carpetas previas reales. Subir directamente a la key final:

- mantiene el naming del pipeline
- soporta multiples tenants y fechas
- deja el input listo para Step Functions

## Camino alternativo: backup que ya existe en S3

Si el backup ya esta en S3 pero no en `raw`, la recomendacion sigue siendo:

- copiarlo o colocarlo en `raw`
- usando el prefijo operativo del pipeline

La razon es mantener:

- trazabilidad
- convencion unica de entrada
- menor acoplamiento con buckets origen

## Paso 4. Preparar el input de Step Functions

Puedes partir de [`examples/execution-input.json`](../../examples/execution-input.json) y adaptarlo.

### Ejemplo minimo

```json
{
  "s3_input_uri": "s3://rds-backup-analytics-dev-raw/mysql-dumps/tenant=tenant-a/backup_date=2026-03-25/tenant-a-202603250300.sql.gz",
  "tenant": "tenant-a",
  "backup_date": "2026-03-25",
  "table_include_list": ["employees"],
  "force_reprocess": false,
  "requested_by": "developer@example.com"
}
```

### Ejemplo para procesar todo el backup

Si quieres procesar todas las tablas del backup, omite `table_include_list`:

```json
{
  "s3_input_uri": "s3://rds-backup-analytics-dev-raw/mysql-dumps/tenant=tenant-a/backup_date=2026-03-25/tenant-a-202603250300.sql.gz",
  "tenant": "tenant-a",
  "backup_date": "2026-03-25",
  "force_reprocess": false,
  "requested_by": "developer@example.com"
}
```

### Recomendacion operativa

Para la primera ejecucion sobre un backup, empieza con una o dos tablas:

- menos coste
- menos volumen
- debugging mas simple

## Paso 5. Lanzar la state machine

### Recurso

State machine:

```text
rds-backup-analytics-dev-mysql-backup-processing
```

### Nombre recomendado de ejecucion

```text
<tenant>-<backupdate>-<scope>-v<n>
```

Ejemplo:

```text
tenant-a-20260325-employees-v1
```

### Resultado esperado

Flujo normal:

```text
ValidateAndRegister
  -> RunTransformer
  -> RegisterGlueCatalog
  -> FinalizeRun
  -> Success
```

## Paso 6. Revisar la ejecucion

### En Step Functions

Comprobar:

- que la ejecucion termina en `Success`
- que cada paso queda en verde

### En DynamoDB

Tabla:

```text
mysql-backup-pipeline-runs
```

Comprobar:

- `run_id`
- `status`
- `tenant`
- `backup_date`

## Paso 7. Revisar logs y manifest

### CloudWatch Logs

Log group del transformador:

```text
/ecs/rds-backup-analytics-dev-backup-transformer
```

Revisar ahi:

- errores de parseo
- warnings
- salida final del manifest

### Manifest

Ruta esperada:

```text
s3://rds-backup-analytics-dev-curated/mysql-backup-manifests/tenant=<tenant>/backup_date=<YYYY-MM-DD>/run_id=<run_id>/manifest.json
```

### Que debe incluir

- `run_id`
- `status`
- `processed_tables`
- `row_count_by_table`
- `warnings`
- `table_schemas`

## Paso 8. Localizar el output Parquet

### Ruta esperada

```text
s3://rds-backup-analytics-dev-curated/mysql-backup-lake/table_name=<table>/tenant=<tenant>/backup_date=<YYYY-MM-DD>/run_id=<run_id>/part-0000.snappy.parquet
```

### Ejemplo

```text
s3://rds-backup-analytics-dev-curated/mysql-backup-lake/table_name=employees/tenant=tenant-a/backup_date=2026-03-25/run_id=run-20260325-173237/part-0000.snappy.parquet
```

## Paso 9. Consultar en Athena

### Reglas basicas

- filtra siempre por `tenant`
- filtra siempre por `backup_date`
- empieza con `LIMIT`
- evita `SELECT *` salvo exploracion rapida

### Ejemplo validado en AWS real

```sql
SELECT *
FROM mysql_backup_lake.employees
WHERE tenant = 'tenant-a'
  AND backup_date = DATE '2026-03-25'
LIMIT 20;
```

```sql
SELECT COUNT(*) AS total_rows
FROM mysql_backup_lake.employees
WHERE tenant = 'tenant-a'
  AND backup_date = DATE '2026-03-25';
```

### Referencia adicional

Mas queries en:

- [`docs/reference/athena-query-examples.md`](../reference/athena-query-examples.md)

## Paso 10. Exportar datos para recuperacion manual

Si necesitas extraer subconjuntos para revisarlos o moverlos a otro flujo, puedes usar `CTAS`.

### Ejemplo

```sql
CREATE TABLE recovery_export_employees
WITH (
  format = 'PARQUET',
  external_location = 's3://rds-backup-analytics-dev-curated/recovery-exports/run-20260325-001/'
) AS
SELECT *
FROM mysql_backup_lake.employees
WHERE tenant = 'tenant-a'
  AND backup_date = DATE '2026-03-25'
  AND id IN ('1', '2', '3');
```

## Paso 11. Preparar inserts manuales

El pipeline no genera inserts automaticamente, pero un developer puede:

1. consultar los registros desde Athena
2. exportarlos a CSV o Parquet
3. transformar el resultado a `INSERT INTO` manualmente o con un script ad hoc

### Recomendacion

No uses este repositorio para reinsercion automatica en origen.

Mantener la recuperacion como paso manual reduce riesgo en el MVP.

## Reproceso

- Si `force_reprocess=false` y ya existe una ejecucion correcta, el control-plane deberia bloquear o advertir segun la implementacion vigente.
- Si se necesita reproceso, lanzar con `force_reprocess=true`.
- El reproceso genera un nuevo `run_id`; no debe sobreescribir silenciosamente outputs previos.

## Troubleshooting rapido

### La Lambda rechaza la entrada

Revisar:

- URI S3
- extension `.sql.gz`
- formato `YYYY-MM-DD` de `backup_date`
- `tenant`

### Fargate falla al poco de arrancar

Revisar:

- permisos S3
- imagen del contenedor
- task definition
- variables de entorno
- logs del grupo `/ecs/rds-backup-analytics-dev-backup-transformer`

### No aparece la tabla en Glue

Revisar:

- si `RegisterGlueCatalog` paso correctamente
- si el `manifest.json` contiene `table_schemas`
- permisos de la Lambda de catalogacion sobre Glue

### Athena no devuelve filas

Revisar:

- tabla correcta en `mysql_backup_lake`
- particiones `tenant` y `backup_date`
- que el `run_id` procesado realmente genero parquet
- filtros demasiado restrictivos

## FAQ

### Tengo el backup en local, tengo que restaurarlo?

No. El flujo principal es:

- local `.sql.gz`
- S3 raw
- Step Functions
- Athena

### Tengo que crear carpetas en S3 antes de subir el archivo?

No. Basta con subir el objeto a la key final.

### Puedo procesar todo el dump de una vez?

Si, pero operativamente conviene empezar por tablas concretas cuando se trata de investigacion o recuperacion puntual.

### Puedo usar este flujo para restaurar datos automaticamente?

No en el MVP. La recuperacion queda como proceso manual y controlado.

## Limitaciones actuales

- El parser MVP no cubre todos los dialectos de `mysqldump`
- Tipos complejos pueden degradarse a `string`
- No hay reinsercion automatica en origen
- La generacion automatica de `INSERT INTO` queda fuera del MVP

## Future evolution

- helper CLI o UI de self-service
- export guiado para recuperacion manual
- tipado mas fino en Glue y Athena
- automatizacion interna para localizar backups y lanzarlos con menos pasos





