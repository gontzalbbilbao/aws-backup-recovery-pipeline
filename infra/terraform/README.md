# Terraform

## Objetivo

Contener la version reusable de la infraestructura validada del proyecto.

## Estructura

- `environments/dev/`: composicion principal y variables de ejemplo
- `modules/`: modulos reutilizables por dominio

## Modulos

- `s3-data-lake`
- `iam`
- `lambda-control-plane`
- `ecs-transformer`
- `step-functions`
- `glue-athena`

## Que despliega

- buckets raw, curated y resultados de Athena
- tabla DynamoDB de ejecuciones
- roles IAM
- Lambdas de control plane
- ECS cluster y task definition
- state machine
- Glue database y recursos de consulta

## Uso basico

1. copiar `environments/dev/terraform.tfvars.example`
2. ajustar valores a tu cuenta
3. ejecutar `terraform init`
4. ejecutar `terraform validate`
5. revisar `terraform plan`

## Nota

El repositorio no incluye artefactos privados ni ARNs reales. Debes ajustar:

- imagen ECR
- red
- empaquetado de Lambdas
- naming segun tu cuenta

