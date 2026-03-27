# AWS dev IAM roles

## Objetivo

Registrar de forma explicita los roles IAM creados manualmente en `eu-west-1` para el entorno `dev` y explicar su responsabilidad.

## Roles

### `rds-backup-analytics-dev-lambda-role`

Responsabilidad:

- ejecutar el control-plane del pipeline

Servicios que lo usan:

- Lambda `validate_and_register`
- Lambda `finalize_run`

Policies:

- `AWSLambdaBasicExecutionRole`
- `rds-backup-analytics-dev-lambda-inline`

### `rds-backup-analytics-dev-ecs-execution-role`

Responsabilidad:

- ejecucion tecnica de la task ECS/Fargate

Servicios que lo usan:

- ECS Task Definition como `execution role`

Policies:

- `AmazonECSTaskExecutionRolePolicy`

### `rds-backup-analytics-dev-ecs-task-role`

Responsabilidad:

- permisos de negocio del transformador

Servicios que lo usan:

- ECS Task Definition como `task role`

Policies:

- `rds-backup-analytics-dev-ecs-task-inline`

### `rds-backup-analytics-dev-glue-crawler-role`

Responsabilidad:

- lectura de curated y operacion del crawler

Servicios que lo usan:

- Glue Crawler

Policies:

- `AWSGlueServiceRole`
- `rds-backup-analytics-dev-glue-inline`

### `rds-backup-analytics-dev-step-functions-role`

Responsabilidad:

- orquestacion entre Lambda, ECS y Glue

Servicios que lo usan:

- Step Functions State Machine

Policies:

- `rds-backup-analytics-dev-step-functions-inline`

### `rds-backup-analytics-dev-glue-catalog-role`

Responsabilidad:

- lectura del manifest en `curated`
- creacion y actualizacion de tablas Glue
- registro de particiones del backup lake

Servicios que lo usan:

- Lambda `rds-backup-analytics-dev-register-glue-catalog`

Policies:

- `AWSLambdaBasicExecutionRole`
- `rds-backup-analytics-dev-glue-catalog-inline`

## Recomendacion operativa

Si un rol o policy no tiene descripcion en AWS, conviene anadirla manualmente para que el entorno siga siendo entendible por otros developers.

Formato recomendado de descripcion:

- que componente usa el rol
- en que entorno
- para que recursos o acciones principales sirve




