# Developer Guide: Query Historical Backups In Athena

## Objetivo

Consultar datos historicos ya procesados desde Athena para analizar incidencias, comparar backups o preparar recuperaciones manuales.

## Reglas de uso

- filtra siempre por `tenant`
- filtra siempre por `backup_date`
- limita columnas y numero de filas durante la exploracion inicial
- evita `SELECT *` salvo inspeccion rapida

## Flujo recomendado

1. identifica `tenant`, `backup_date` y la tabla de negocio
2. ejecuta una query acotada con `LIMIT`
3. anade filtros funcionales como `employee_id`, `establishment_id` o `id`
4. si necesitas exportar resultados, usa `CTAS` a un prefijo controlado

## Ejemplo rapido

```sql
SELECT id, employee_id, establishment_id, created_at, updated_at
FROM mysql_backup_lake.absence_establishment
WHERE tenant = 'tenant-a'
  AND backup_date = DATE '2026-03-24'
  AND employee_id = 12345
LIMIT 100;
```

## Ejemplo validado en AWS real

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

## Comparar backups

```sql
SELECT current.id,
       previous.updated_at AS previous_updated_at,
       current.updated_at AS current_updated_at
FROM mysql_backup_lake.absence_establishment previous
JOIN mysql_backup_lake.absence_establishment current
  ON previous.tenant = current.tenant
 AND previous.id = current.id
WHERE previous.tenant = 'tenant-a'
  AND previous.backup_date = DATE '2026-03-10'
  AND current.backup_date = DATE '2026-03-24';
```

## Export controlado para recuperacion

```sql
CREATE TABLE recovery_export_absence_establishment
WITH (
  format = 'PARQUET',
  external_location = 's3://company-data-curated/recovery-exports/run-20260325-001/'
) AS
SELECT *
FROM mysql_backup_lake.absence_establishment
WHERE tenant = 'tenant-a'
  AND backup_date = DATE '2026-03-24'
  AND id IN (1, 2, 3);
```

## Limitaciones conocidas

- el esquema puede variar entre backups
- algunas columnas ambiguas pueden llegar como `string`
- el catalogo principal se registra explicitamente en Glue
