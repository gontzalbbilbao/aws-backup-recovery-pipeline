# Athena Query Examples

## Tabla completa de un backup

```sql
SELECT *
FROM mysql_backup_lake.absence_establishment
WHERE tenant = 'tenant-a'
  AND backup_date = DATE '2026-03-24'
LIMIT 100;
```

## Filtrado por employee_id

```sql
SELECT *
FROM mysql_backup_lake.absence_establishment
WHERE tenant = 'tenant-a'
  AND backup_date = DATE '2026-03-24'
  AND employee_id = 12345;
```

## Filtrado por fecha funcional

```sql
SELECT *
FROM mysql_backup_lake.absence_establishment
WHERE tenant = 'tenant-a'
  AND backup_date = DATE '2026-03-24'
  AND created_at >= TIMESTAMP '2024-05-01 00:00:00'
  AND created_at < TIMESTAMP '2024-06-01 00:00:00';
```

## Comparacion entre backups

```sql
SELECT a.id,
       a.updated_at AS old_updated_at,
       b.updated_at AS new_updated_at
FROM mysql_backup_lake.absence_establishment a
JOIN mysql_backup_lake.absence_establishment b
  ON a.tenant = b.tenant
 AND a.id = b.id
WHERE a.tenant = 'tenant-a'
  AND a.backup_date = DATE '2026-03-10'
  AND b.backup_date = DATE '2026-03-24';
```

## Conteo por backup

```sql
SELECT backup_date, COUNT(*) AS row_count
FROM mysql_backup_lake.absence_establishment
WHERE tenant = 'tenant-a'
GROUP BY backup_date
ORDER BY backup_date DESC;
```

## Validacion real del MVP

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




