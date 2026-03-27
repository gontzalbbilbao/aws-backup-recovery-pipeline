# Terraform Deployment Guide

## Objetivo

Explicar como usar la version reusable de Terraform para desplegar el proyecto sin depender de la cuenta AWS donde se valido inicialmente.

## Que contiene

Terraform modela:

- buckets S3
- IAM
- Lambdas de control plane
- ECS Fargate para el transformador
- Step Functions
- Glue y Athena

## Punto de entrada

- [infra/terraform/README.md](../../infra/terraform/README.md)

## Flujo recomendado

0. regenerar primero los artefactos locales
1. copiar `terraform.tfvars.example`
2. ajustar naming, red, artefactos y ARNs segun tu entorno
3. ejecutar `terraform init`
4. ejecutar `terraform validate`
5. revisar `terraform plan`
6. aplicar solo cuando los artefactos ya existan

## Que debes parametrizar

- `name_prefix`
- buckets
- VPC y subnets privadas
- security groups
- URI de la imagen ECR
- ZIPs de Lambda

## Artefactos que deben existir antes de `terraform apply`

### ZIP del control-plane

```powershell
New-Item -ItemType Directory -Force artifacts | Out-Null
Compress-Archive -Path services/control-plane/src/* -DestinationPath artifacts/control-plane.zip -Force
```

### Imagen del transformador

```powershell
docker build -t rds-backup-analytics-dev-backup-transformer:0.2.0 ./services/backup-transformer
```

Si la vas a publicar en ECR:

```powershell
docker tag rds-backup-analytics-dev-backup-transformer:0.2.0 123456789012.dkr.ecr.eu-west-1.amazonaws.com/rds-backup-analytics-dev/backup-transformer:0.2.0
docker push 123456789012.dkr.ecr.eu-west-1.amazonaws.com/rds-backup-analytics-dev/backup-transformer:0.2.0
```

## Importante

Terraform reusable refleja el flujo final validado:

- `register_glue_catalog` existe como Lambda dedicada
- Glue Crawler no es el camino principal
- el layout curated usa `table_name -> tenant -> backup_date -> run_id`
