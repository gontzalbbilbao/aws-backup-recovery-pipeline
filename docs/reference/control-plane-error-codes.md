# Control-plane error codes

## Objetivo

Documentar los codigos de error del control-plane para que el pipeline, los logs y futuras notificaciones puedan hablar un lenguaje consistente.

## Codigos

### `MISSING_REQUIRED_FIELDS`

Faltan uno o varios campos obligatorios de entrada.

### `INVALID_S3_URI`

La ruta recibida en `s3_input_uri` no cumple el formato `s3://bucket/key`.

### `INVALID_INPUT_EXTENSION`

El objeto recibido no termina en `.sql.gz`.

### `INVALID_TENANT`

El `tenant` no cumple el patron permitido.

### `INVALID_BACKUP_DATE`

`backup_date` no sigue el formato `YYYY-MM-DD`.

### `INVALID_TABLE_INCLUDE_LIST`

`table_include_list` no es una lista valida de strings.

### `INVALID_TABLE_NAME`

Uno de los nombres de tabla no cumple el patron permitido para el MVP.

### `S3_OBJECT_NOT_FOUND`

El objeto indicado no existe o no puede localizarse en S3.

### `EMPTY_INPUT_OBJECT`

El objeto existe pero su tamano es cero.

### `MISSING_RUN_ID`

La finalizacion de la ejecucion no recibe un `run_id` valido.




