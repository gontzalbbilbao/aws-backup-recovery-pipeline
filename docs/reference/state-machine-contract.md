# State machine contract

## Objetivo

Documentar el contrato entre los pasos de la orquestacion para que Step Functions, Lambda y Fargate hablen el mismo idioma.

## Flujo

### 1. Entrada de ejecucion

Campos de entrada previstos:

- `s3_input_uri`
- `tenant`
- `backup_date`
- `table_include_list`
- `force_reprocess`
- `requested_by`

### 2. `ValidateAndRegister`

Responsabilidad:

- validar input
- comprobar objeto S3
- generar `run_id`
- registrar estado inicial

Salida principal:

- contrato de trabajo para el transformador

### 3. `RunTransformer`

Responsabilidad:

- ejecutar el transformador en ECS Fargate
- procesar el dump
- publicar `Parquet`, `manifest.json` y `table_schemas`

Entrada:

- salida completa del control-plane serializada en `PIPELINE_PAYLOAD`

Salida principal efectiva en Step Functions:

- metadatos de ECS `runTask.sync`

Salida funcional del transformador:

- queda publicada en `manifest.json`
- incluye `processed_tables`
- `row_count_by_table`
- `warnings`
- `table_schemas`

### 4. `RegisterGlueCatalog`

Responsabilidad:

- leer `manifest.json`
- crear o actualizar una tabla Glue por entidad de negocio
- registrar particiones por `tenant` y `backup_date`
- aplicar compatibilidad de esquema por union de columnas

Entrada:

- `run_id`
- `tenant`
- `backup_date`
- `manifest_prefix`

### 5. `FinalizeRun`

Responsabilidad:

- actualizar el estado de la ejecucion en DynamoDB
- registrar hora de cierre
- persistir error si aplica

Entrada de exito:

- `run_id`
- `status=SUCCEEDED`
- `transformer`
- `glue_catalog`

Entrada de fallo:

- `run_id` cuando exista
- `status=FAILED`
- `error`
- `transformer` cuando exista

## Limitaciones conocidas

- si falla la validacion inicial antes de construir `control_plane`, no siempre existira `run_id`
- el `status` funcional del transformador se considera `SUCCEEDED` cuando `runTask.sync` completa correctamente y la catalogacion explicita tambien termina en exito




