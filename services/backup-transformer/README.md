# Backup Transformer

## Objetivo

Transformar un dump MySQL comprimido en datasets `Parquet` por tabla y generar un `manifest.json` que sirva como fuente de verdad operativa y de catalogacion.

## Responsabilidades

- descargar el dump desde S3
- descomprimirlo
- parsear `CREATE TABLE` e `INSERT INTO ... VALUES`
- filtrar tablas si aplica
- escribir salida `Parquet`
- generar `table_schemas` y estadisticas

## Entradas

- variable de entorno `PIPELINE_PAYLOAD`
- bucket raw y key del dump

### `PIPELINE_PAYLOAD`

`PIPELINE_PAYLOAD` lo inyecta Step Functions en el estado `RunTransformer`.

Contiene el contexto serializado del run, por ejemplo:

- `run_id`
- `tenant`
- `backup_date`
- `s3_input_uri`
- `source_bucket`
- `source_key`
- `output_prefix`
- `manifest_prefix`
- tablas solicitadas y metadatos operativos

El transformador usa ese payload como contrato de entrada para no depender de flags sueltos ni configuracion duplicada.

## Salidas

- `Parquet` en `mysql-backup-lake/table_name=<table>/tenant=<tenant>/backup_date=<date>/run_id=<run_id>/`
- `manifest.json`
- `error_report.json` cuando aplica

## Ficheros principales

- [src/main.py](src/main.py)
- [src/parser.py](src/parser.py)
- [src/writer.py](src/writer.py)

## Como regenerar la imagen

Desde la raiz del repositorio:

```powershell
docker build -t rds-backup-analytics-dev-backup-transformer:0.2.0 ./services/backup-transformer
```

Si la vas a publicar en ECR:

```powershell
docker tag rds-backup-analytics-dev-backup-transformer:0.2.0 123456789012.dkr.ecr.eu-west-1.amazonaws.com/rds-backup-analytics-dev/backup-transformer:0.2.0
docker push 123456789012.dkr.ecr.eu-west-1.amazonaws.com/rds-backup-analytics-dev/backup-transformer:0.2.0
```

## Que regenerar antes de desplegar

Si cambias codigo del transformador:

1. reconstruir la imagen Docker
2. volver a etiquetarla para el registry de destino
3. volver a publicarla en ECR
4. actualizar la task definition o la referencia usada por Terraform

