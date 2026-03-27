# RDS Backup Analytics Architecture

- Fecha: 2026-03-25
- Estado: Accepted
- Scope: MVP validado en AWS y traducido a Terraform reusable

## Contexto

El equipo necesita consultar datos historicos contenidos en backups MySQL comprimidos (`.sql.gz`) ya almacenados en S3. El flujo tradicional de descargar el dump, restaurarlo en local e inspeccionarlo manualmente no escala, ralentiza la investigacion y depende demasiado de conocimiento no documentado.

## Decision

Se adopta un pipeline bajo demanda con:

- `S3 raw` para dumps originales
- `Step Functions` para orquestacion
- `Lambda` para validacion, catalogacion y cierre
- `ECS Fargate` para parseo y transformacion a `Parquet`
- `S3 curated` para datasets resultantes
- `Glue Data Catalog` para tablas y particiones
- `Athena` para consulta historica
- `Terraform` como version reusable de la arquitectura validada

## Decisiones derivadas

### El dump comprimido es la entrada, no el formato de consulta

El `.sql.gz` se preserva en `raw` y se consume para materializar una capa analitica reutilizable. No se consulta directamente con Athena.

### La salida final es `Parquet`

`Parquet` reduce volumen escaneado, mejora tiempos de consulta y permite un uso puntual con mejor relacion coste/valor.

### `ECS Fargate` es el motor del transformador

La descompresion, el parseo SQL y la escritura de datasets superan el caso de uso comodo de una Lambda unica. Fargate ofrece margen de CPU, memoria y tiempo sin gestionar servidores.

### Glue Crawler deja de ser el camino principal

La version final validada no depende de un crawler generico. El pipeline registra explicitamente tablas y particiones con una Lambda dedicada, porque:

- crea una tabla Glue por entidad de negocio
- soporta mejor multiples tenants y fechas
- evita catalogacion ambigua desde la raiz del bucket

### Terraform se mantiene alineado con el flujo real

La infraestructura reusable no modela una idea teorica del sistema, sino la arquitectura ya validada manualmente en AWS.

## Layout final de datos

```text
raw:
s3://<raw-bucket>/mysql-dumps/tenant=<tenant>/backup_date=<YYYY-MM-DD>/<file>.sql.gz

curated:
s3://<curated-bucket>/mysql-backup-lake/table_name=<table>/tenant=<tenant>/backup_date=<YYYY-MM-DD>/run_id=<run_id>/part-0000.snappy.parquet

manifests:
s3://<curated-bucket>/mysql-backup-manifests/tenant=<tenant>/backup_date=<YYYY-MM-DD>/run_id=<run_id>/manifest.json
```

## Consecuencias positivas

- elimina restauraciones locales para consultas puntuales
- facilita comparar backups por fecha
- aprovecha backups ya existentes en infraestructura
- deja trazabilidad con `run_id`, `manifest.json` y estado de ejecucion
- separa claramente transformacion, catalogacion y cierre operativo

## Consecuencias negativas

- requiere un parser suficiente para el dialecto de dump tratado
- el tipado sigue siendo conservador en el MVP
- no resuelve reinsercion automatica en origen

## Limitaciones conocidas

- parser centrado en `CREATE TABLE` e `INSERT INTO ... VALUES`
- tipos ambiguos pueden degradarse a `string`
- dialectos SQL exoticos y BLOBs requieren hardening posterior
- la recuperacion final sigue siendo un paso manual y controlado

## Evolucion futura

- helper CLI o UI de self-service
- tipado mas fino en Glue y Athena
- observabilidad y alertado mas completos
- fallback con MySQL temporal para dumps no compatibles


