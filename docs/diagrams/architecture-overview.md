# Architecture Diagram

```mermaid
flowchart LR
  A["MySQL backup (.sql.gz)"] --> B["S3 raw"]
  B --> C["Step Functions"]
  C --> D["Lambda: validate_and_register"]
  D --> E["ECS Fargate: backup-transformer"]
  E --> F["Lambda: register_glue_catalog"]
  F --> G["Lambda: finalize_run"]
  G --> H["Glue Data Catalog"]
  H --> I["Athena"]
```
