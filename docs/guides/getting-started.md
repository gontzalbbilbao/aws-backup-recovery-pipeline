# Getting Started

## Objetivo

Ayudar a un lector nuevo a entender rapidamente que hace el proyecto y cual es el camino correcto para usarlo o replicarlo.

## Orden recomendado

1. Leer el [README](../../README.md)
2. Leer [Architecture Overview](architecture-overview.md)
3. Elegir uno de estos caminos:
   - [Terraform Deployment Guide](terraform-deployment-guide.md)
   - [AWS Manual Validation Guide](aws-manual-validation-guide.md)
4. Si quieres operar el flujo ya desplegado, ir al [Runbook](../runbooks/mysql-backup-recovery-pipeline.md)

## Si quieres replicar el proyecto

- infraestructura reusable: `infra/terraform`
- servicios: `services/backup-transformer` y `services/control-plane`
- orquestacion: `state-machines/backup-processing.asl.json.tftpl`

## Si quieres usarlo operativamente

Necesitas:

- un backup `.sql.gz`
- acceso al entorno AWS
- subir el backup a `raw`
- lanzar la state machine
- consultar en Athena

## Si quieres entender como se construyo

La secuencia replicable esta en:

- [github-issues](../../github-issues)
- [github-issues/phases](../../github-issues/phases)
