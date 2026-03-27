# AWS Console And CLI Strategy

## Objetivo

Definir como documentar y ejecutar pasos reales en AWS sin perder ni claridad visual ni reproducibilidad tecnica.

## Regla del proyecto

Cuando un paso requiera crear, configurar o validar recursos reales en AWS, se documentan siempre dos caminos:

- opcion 1: AWS Console
- opcion 2: AWS CLI

## Por que se hace asi

### AWS Console

Sirve para:

- validar visualmente que el recurso existe
- aprender el flujo real del servicio
- describir pasos claros para portfolio y runbooks

### AWS CLI

Sirve para:

- reproducibilidad
- trazabilidad tecnica
- preparacion para IaC y automatizacion
- pruebas repetibles

## Como documentar cada paso

Cada paso real en AWS deberia incluir:

1. objetivo del paso
2. opcion AWS Console
3. opcion AWS CLI
4. resultado esperado
5. validacion
