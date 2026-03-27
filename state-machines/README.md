# State Machines

## Objetivo

Definir la orquestacion del pipeline y el contrato entre estados.

## State machine principal

- [backup-processing.asl.json.tftpl](backup-processing.asl.json.tftpl)

## Flujo

```text
ValidateAndRegister
  -> RunTransformer
  -> RegisterGlueCatalog
  -> FinalizeRun
```

## Plantilla Terraform

El ASL del repositorio no es JSON final, sino una plantilla renderizada por Terraform.

Usa placeholders para:

- Lambdas
- cluster ECS
- task definition
- subnets
- security groups

Eso permite reutilizar la definicion desde Terraform o adaptarla a otra cuenta.

