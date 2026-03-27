# AWS dev lambdas

## Objetivo

Registrar las Lambdas manuales creadas en `dev` para el control-plane y la catalogacion del pipeline.

## Funciones creadas

### `rds-backup-analytics-dev-validate-and-register`

Handler:

```text
handler.validate_and_register
```

Responsabilidad:

- validar input
- comprobar S3
- generar `run_id`
- registrar inicio de ejecucion

### `rds-backup-analytics-dev-finalize-run`

Handler:

```text
handler.finalize_run
```

Responsabilidad:

- cerrar ejecucion
- actualizar estado final
- persistir errores si existen

### `rds-backup-analytics-dev-register-glue-catalog`

Handler:

```text
catalog.register_glue_catalog
```

Responsabilidad:

- leer `manifest.json` desde `curated`
- crear o actualizar tablas Glue por entidad de negocio
- registrar particiones por `tenant` y `backup_date`
- aplicar la regla MVP de compatibilidad de esquema

## Artefacto compartido

Las tres funciones usan el mismo zip:

```text
artifacts/control-plane.zip
```

Ese artefacto se genera localmente a partir de `services/control-plane/src/` y no forma parte del contenido versionado del repositorio.

## Variables de entorno usadas

```text
RUNS_TABLE_NAME = mysql-backup-pipeline-runs
```

Variables adicionales de la Lambda de catalogo:

```text
CURATED_BUCKET_NAME = rds-backup-analytics-dev-curated
GLUE_DATABASE_NAME = mysql_backup_lake
```

## Nota importante

El nombre de la funcion Lambda y el nombre del rol IAM no deben confundirse:

- funcion: componente ejecutable
- rol: identidad IAM que la funcion asume en ejecucion




