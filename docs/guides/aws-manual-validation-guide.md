# AWS Manual Validation Guide

## Objetivo

Explicar el orden correcto para replicar manualmente el proyecto en AWS antes o ademas de Terraform.

## Orden recomendado

1. storage base
2. IAM
3. regeneracion y publicacion de artefactos
4. Lambdas
5. ECS cluster y task definition
6. Step Functions
7. validacion real con backup

## Documentacion detallada

La secuencia replicable esta en:

- [github-issues](../../github-issues)
- [github-issues/phases](../../github-issues/phases)

## Uso recomendado de esta guia

- si quieres aprender el flujo real de consola
- si quieres reproducir la arquitectura en una cuenta nueva
- si quieres contrastar Terraform con la validacion manual

## Artefactos que debes regenerar antes de la publicacion manual

### ZIP del control-plane

```powershell
New-Item -ItemType Directory -Force artifacts | Out-Null
Compress-Archive -Path services/control-plane/src/* -DestinationPath artifacts/control-plane.zip -Force
```

### Imagen del transformador

```powershell
docker build -t rds-backup-analytics-dev-backup-transformer:0.2.0 ./services/backup-transformer
```

Si la vas a subir a ECR:

```powershell
docker tag rds-backup-analytics-dev-backup-transformer:0.2.0 123456789012.dkr.ecr.eu-west-1.amazonaws.com/rds-backup-analytics-dev/backup-transformer:0.2.0
docker push 123456789012.dkr.ecr.eu-west-1.amazonaws.com/rds-backup-analytics-dev/backup-transformer:0.2.0
```

## Operacion posterior

Una vez desplegado el entorno, la guia operativa correcta ya no es esta, sino el [Runbook](../runbooks/mysql-backup-recovery-pipeline.md).
