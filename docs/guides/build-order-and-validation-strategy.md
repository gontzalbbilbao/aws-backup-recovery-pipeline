# Build Order And Validation Strategy

## Objetivo

Dejar por escrito el criterio de construccion del proyecto para evitar una falsa sensacion de avance basada solo en IaC o documentacion.

## Regla principal

La construccion del MVP se prioriza por operatividad del flujo, no por cierre temprano de Terraform.

Eso significa:

- primero se construyen y ajustan los servicios
- despues se valida el flujo end-to-end
- Terraform acompana el desarrollo
- la validacion final de IaC se hace cuando el sistema ya funciona

## Orden recomendado

1. definir la base del entorno y el naming
2. implementar control plane
3. implementar transformacion en Fargate
4. orquestar la state machine
5. validar el flujo real con un backup
6. alinear Terraform con el estado validado
7. cerrar runbook y narrativa publica

## Por que este orden es mejor

Si Terraform se cierra demasiado pronto, acaba modelando servicios cuyo contrato todavia no es estable. Eso genera retrabajo y valida una arquitectura aun no demostrada.

En cambio, cuando el flujo ya funciona:

- los contratos entre componentes son reales
- Terraform se ajusta a decisiones ya probadas
- el proyecto queda mejor defendido tecnicamente

## Que se valida en cada etapa

### Durante la construccion

- contratos de entrada y salida
- parser y transformacion
- logs, manifests y errores
- coherencia de rutas S3
- integracion funcional entre servicios

### Al final

- `terraform fmt`
- `terraform validate`
- variables finales
- permisos
- despliegue reusable
