# Control Plane

## Objetivo

Resolver la logica serverless ligera del pipeline: validacion inicial, registro del catalogo Glue y cierre de ejecucion.

## Lambdas incluidas

### validate_and_register

- valida el input
- comprueba el backup en S3
- genera `run_id`
- registra el inicio del run

### register_glue_catalog

- lee `manifest.json`
- crea o actualiza tablas Glue
- registra particiones por `tenant` y `backup_date`

### finalize_run

- persiste el estado final de la ejecucion
- registra metadatos de cierre y error cuando aplica

## Ficheros principales

- [src/handler.py](src/handler.py)
- [src/catalog.py](src/catalog.py)

## Artefacto de despliegue

El repositorio mantiene aqui la fuente de verdad.

El zip que se sube a Lambda:

- se genera localmente
- se guarda temporalmente en `artifacts/control-plane.zip`
- no debe versionarse en Git

En otras palabras:

- `services/control-plane/src/` = codigo fuente
- `artifacts/control-plane.zip` = salida empaquetada para despliegue

## Como generar `artifacts/control-plane.zip`

Desde la raiz del repositorio:

```powershell
New-Item -ItemType Directory -Force artifacts | Out-Null
Compress-Archive -Path services/control-plane/src/* -DestinationPath artifacts/control-plane.zip -Force
```

## Que debe contener el zip

El zip debe dejar en la raiz:

- `handler.py`
- `catalog.py`

Eso es importante porque Lambda resuelve los handlers como:

- `handler.validate_and_register`
- `handler.finalize_run`
- `catalog.register_glue_catalog`

## Que regenerar antes de desplegar

Si cambias codigo del control-plane:

1. regenerar `artifacts/control-plane.zip`
2. subir el zip a las Lambdas afectadas
3. si usas Terraform, comprobar que `lambda_artifact_path` apunta al zip correcto

