# AWS dev Step Functions

## Objetivo

Registrar la state machine manual creada en el entorno `dev` y el contrato operacional que conecta los recursos reales.

## State machine

Nombre:

```text
rds-backup-analytics-dev-mysql-backup-processing
```

Tipo:

- `Standard`

Rol:

- `rds-backup-analytics-dev-step-functions-role`

## Recursos conectados

### Lambda inicial

- `rds-backup-analytics-dev-validate-and-register`

### ECS

- cluster: `rds-backup-analytics-dev-cluster`
- task definition: `rds-backup-analytics-dev-backup-transformer:2`
- container: `backup-transformer`

### Red para Fargate

- subnets privadas de la VPC de aplicacion del entorno `dev`
- security group dedicado para la task Fargate del transformador

### Lambda de catalogacion

- `rds-backup-analytics-dev-register-glue-catalog`

### Lambda final

- `rds-backup-analytics-dev-finalize-run`

## Flujo logico

```text
ValidateAndRegister
  -> RunTransformer
  -> RegisterGlueCatalog
  -> FinalizeRun
  -> Success

Errores:
ValidateAndRegister / RunTransformer / RegisterGlueCatalog / FinalizeRun
  -> MarkFailure
  -> Failure
```

## Nota operativa

La state machine ya ha quedado validada en AWS real dentro de la issue 14. El crawler deja de ser el mecanismo principal de catalogacion; el flujo operativo usa una Lambda dedicada para registrar explicitamente tablas y particiones en Glue.




