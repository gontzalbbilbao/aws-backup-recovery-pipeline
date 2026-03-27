# State Machine Guide

## Objetivo

Explicar el contrato y el flujo final de la state machine sin bajar directamente al ASL.

## Secuencia final

```text
ValidateAndRegister
  -> RunTransformer
  -> RegisterGlueCatalog
  -> FinalizeRun
  -> Success
```

En caso de error:

```text
... -> MarkFailure -> Failure
```

## Que hace cada estado

### ValidateAndRegister

- valida `s3_input_uri`, `tenant` y `backup_date`
- genera `run_id`
- registra el inicio en DynamoDB

### RunTransformer

- lanza la task ECS/Fargate
- inyecta `PIPELINE_PAYLOAD`
- espera a que el contenedor termine

### RegisterGlueCatalog

- lee el `manifest.json`
- crea o actualiza tablas Glue
- registra particiones por `tenant` y `backup_date`

### FinalizeRun

- persiste el resultado final del run
- registra error o exito

## Documentos relacionados

- [state-machine-contract.md](../reference/state-machine-contract.md)
- [state-machines/README.md](../../state-machines/README.md)
