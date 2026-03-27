# ECR transformer image

## Objetivo

Registrar la primera imagen publicada del transformador en el entorno `dev`.

## Repositorio ECR

```text
123456789012.dkr.ecr.eu-west-1.amazonaws.com/rds-backup-analytics-dev/backup-transformer
```

## Primera version publicada

- tag: `0.1.0`
- digest: `sha256:a39abfa333003ee74f0d5c300a451d9bbdf6ac726e3f5186a63fa23a5a3b49b9`

## Build local utilizada

Etiqueta local:

```text
rds-backup-analytics-dev-backup-transformer:0.1.0
```

## Relacion entre etiquetas

La imagen local se construye con un nombre corto y luego se vuelve a etiquetar con el URI completo de ECR antes de hacer `push`.

## Nota operativa

Si Docker Desktop no esta arrancado, la build local fallara aunque la autenticacion contra ECR haya sido correcta.




