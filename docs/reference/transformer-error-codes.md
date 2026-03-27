# Transformer error codes

## Objetivo

Documentar los codigos de error y warning del transformador para facilitar troubleshooting e integracion futura con Step Functions y observabilidad.

## Codigos de error

### `INVALID_S3_URI`

La URI de entrada no cumple el formato esperado `s3://bucket/key`.

### `INVALID_GZIP`

El objeto leido no puede abrirse como gzip valido.

### `FAILED_PARSE`

El parser no ha podido interpretar una o varias filas `INSERT INTO ... VALUES`.

### `UNEXPECTED_TRANSFORMER_ERROR`

Se ha producido un error no clasificado en esta fase del MVP.

## Warnings

### Requested tables not found in dump

El usuario solicito una o varias tablas que no aparecieron en el dump parseado.

### Column count mismatch

El numero de columnas detectado en el esquema no coincide con el numero de valores de una fila. En ese caso se hace fallback a nombres genericos `col_N`.




