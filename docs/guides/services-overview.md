# Services Overview

## Objetivo

Describir el papel de cada servicio del repositorio sin obligar a leer todo el codigo.

## Backup Transformer

Ubicacion:

- [services/backup-transformer](../../services/backup-transformer)

Responsabilidad:

- descargar el dump desde S3
- descomprimirlo
- parsear tablas y `INSERT INTO ... VALUES`
- escribir `Parquet`
- generar `manifest.json` con `table_schemas`

## Control Plane

Ubicacion:

- [services/control-plane](../../services/control-plane)

Responsabilidad:

- validar entrada y abrir el run
- registrar explicitamente Glue
- cerrar la ejecucion

## State Machine

Ubicacion:

- [state-machines/backup-processing.asl.json.tftpl](../../state-machines/backup-processing.asl.json.tftpl)

Responsabilidad:

- coordinar el flujo completo
- propagar contexto entre pasos
- desviar a fallo si una etapa rompe

## Infraestructura

Ubicacion:

- [infra/terraform](../../infra/terraform)

Responsabilidad:

- reproducir el entorno validado con parametros reutilizables
