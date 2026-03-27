# RDS Backup Analytics

Pipeline serverless en AWS para consultar y recuperar datos historicos desde backups MySQL comprimidos (`.sql.gz`) sin restaurarlos en local. El proyecto aprovecha backups ya almacenados en la infraestructura, los transforma a `Parquet`, registra tablas y particiones en Glue y los deja consultables desde Athena.

## Problema real

Cuando un equipo necesita revisar un backup antiguo suele acabar haciendo siempre lo mismo:

1. descargar el dump
2. restaurarlo en local
3. inspeccionar tablas a mano
4. extraer registros concretos
5. repetir el proceso si quiere comparar otra fecha

Ese flujo:

- consume mucho tiempo
- depende del entorno local de un developer
- dificulta comparar backups de distintas fechas
- no deja trazabilidad consistente

Este proyecto sustituye ese proceso por un pipeline reproducible y orientado a consulta puntual.

## Solucion

El flujo final validado es:

```mermaid
flowchart LR
  A["MySQL backup (.sql.gz)"] --> B["S3 raw"]
  B --> C["Step Functions"]
  C --> D["Lambda: validate_and_register"]
  D --> E["ECS Fargate: backup-transformer"]
  E --> F["Lambda: register_glue_catalog"]
  F --> G["Lambda: finalize_run"]
  G --> H["Glue Data Catalog"]
  H --> I["Athena"]
```

### Resultado

- los dumps siguen preservados en `raw`
- cada tabla procesada se escribe en `Parquet`
- Glue crea una tabla por entidad de negocio
- Athena puede consultar por `tenant` y `backup_date`
- cada ejecucion deja `run_id`, `manifest.json`, logs y trazabilidad operativa

## Arquitectura validada

### Entrada

- `S3 raw` almacena el backup comprimido con este prefijo:

```text
s3://<raw-bucket>/mysql-dumps/tenant=<tenant>/backup_date=<YYYY-MM-DD>/<file>.sql.gz
```

### Procesamiento

- `Step Functions` orquesta el flujo
- `validate_and_register` valida la entrada y genera `run_id`
- `ECS Fargate` descomprime, parsea y transforma el dump
- `register_glue_catalog` crea o actualiza tablas Glue y registra particiones
- `finalize_run` persiste el estado final de la ejecucion

### Salida

```text
s3://<curated-bucket>/mysql-backup-lake/table_name=<table>/tenant=<tenant>/backup_date=<YYYY-MM-DD>/run_id=<run_id>/part-0000.snappy.parquet
```

```text
s3://<curated-bucket>/mysql-backup-manifests/tenant=<tenant>/backup_date=<YYYY-MM-DD>/run_id=<run_id>/manifest.json
```

## Stack

- `AWS S3`
- `AWS Lambda`
- `AWS ECS Fargate`
- `AWS Step Functions`
- `AWS Glue Data Catalog`
- `AWS Athena`
- `Terraform`
- `Python 3.12`

## Resultados reales obtenidos en AWS

El proyecto no se ha quedado en teoria ni en IaC:

- el flujo se valido en una cuenta AWS real
- se proceso un backup real `.sql.gz`
- se genero `Parquet` en `curated`
- se escribio `manifest.json`
- Glue creo correctamente tablas y particiones
- Athena devolvio resultados validos sobre los datos procesados

## Quick Start

### 1. Entender el proyecto

- [Getting Started](docs/guides/getting-started.md)
- [Architecture Overview](docs/guides/architecture-overview.md)

### 2. Elegir camino

- si quieres **replicarlo en AWS manualmente**:
  [AWS Manual Validation Guide](docs/guides/aws-manual-validation-guide.md)
- si quieres **desplegarlo con Terraform reusable**:
  [Terraform Deployment Guide](docs/guides/terraform-deployment-guide.md)

### 3. Operarlo

- [Runbook: MySQL Backup Recovery Pipeline](docs/runbooks/mysql-backup-recovery-pipeline.md)
- [Athena Query Examples](docs/reference/athena-query-examples.md)

## Diagramas

### Arquitectura AWS validada

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/rds-backup-analytics-architecture-oscuro.drawio.png">
  <img alt="RDS Backup Analytics - Arquitectura validada en AWS" src="docs/diagrams/rds-backup-analytics-architecture-claro.drawio.png">
</picture>

- [Architecture Diagram Notes](docs/diagrams/architecture-overview.md)

### Flujo de Step Functions

![Step Functions Flow](docs/diagrams/rds-backup-analytics-step-functions-flow.png)

- [Step Functions Diagram Notes](docs/diagrams/step-functions-flow.md)

## Estructura del repositorio

```text
docs/
  architecture/
  diagrams/
  guides/
  plans/
  reference/
  runbooks/
examples/
github-issues/
  phases/
infra/terraform/
services/
  backup-transformer/
  control-plane/
state-machines/
```

## Documentacion principal

### Vision y decisiones

- [RDS Backup Analytics Architecture](docs/architecture/rds-backup-analytics-architecture.md)
- [RDS Backup Analytics Design](docs/plans/rds-backup-analytics-design.md)

### Guias limpias

- [Getting Started](docs/guides/getting-started.md)
- [Architecture Overview](docs/guides/architecture-overview.md)
- [Services Overview](docs/guides/services-overview.md)
- [State Machine Guide](docs/guides/state-machine-guide.md)
- [Terraform Deployment Guide](docs/guides/terraform-deployment-guide.md)
- [AWS Manual Validation Guide](docs/guides/aws-manual-validation-guide.md)

### Operacion

- [Runbook](docs/runbooks/mysql-backup-recovery-pipeline.md)
- [Athena Query Examples](docs/reference/athena-query-examples.md)

### Documentacion tecnica por seccion

- [Terraform README](infra/terraform/README.md)
- [Backup Transformer README](services/backup-transformer/README.md)
- [Control Plane README](services/control-plane/README.md)
- [State Machines README](state-machines/README.md)

## Codigo incluido

El repositorio incluye la implementacion necesaria para replicar el proyecto:

- `services/control-plane/src/`
- `services/control-plane/tests/`
- `services/control-plane/requirements.txt`
- `services/backup-transformer/src/`
- `services/backup-transformer/tests/`
- `services/backup-transformer/Dockerfile`
- `services/backup-transformer/requirements.txt`
- `state-machines/backup-processing.asl.json.tftpl`
- `infra/terraform/`

Los artefactos empaquetados, como `artifacts/control-plane.zip`, se generan localmente y no forman parte del contenido versionado del repositorio.

## Github Issues Replicables

El repositorio mantiene una secuencia reutilizable de issues para reconstruir el proyecto o trasladarlo a otro backlog:

- [github-issues](github-issues/)
- [phases](github-issues/phases/)

Esto permite:

- rehacer el proyecto en otra cuenta
- trasladarlo a GitHub o Jira
- seguir un orden de construccion ya validado

## Limitaciones conocidas

- el parser MVP se centra en `CREATE TABLE` e `INSERT INTO ... VALUES`
- algunos tipos pueden degradarse a `string`
- no hay restauracion automatica en MySQL origen
- la generacion de `INSERT INTO` queda fuera del MVP
- backups con SQL exotico o BLOBs requieren hardening adicional

## Evolucion futura

- helper CLI o UI de self-service
- mas observabilidad y taxonomia de errores
- tipado mas fino en Glue y Athena
- fallback controlado con MySQL temporal si el parser no cubre un dump

## Nota de privacidad

Los ejemplos del repositorio usan tenants, buckets, rutas y account IDs genericos. La documentacion publica evita exponer nombres reales de clientes, personas o infraestructura privada.
