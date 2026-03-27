# Step Functions Diagram

```mermaid
flowchart TD
  A["ValidateAndRegister"] --> B["RunTransformer"]
  B --> C["RegisterGlueCatalog"]
  C --> D["FinalizeRun"]
  D --> E["Success"]

  A -. error .-> F["MarkFailure"]
  B -. error .-> F
  C -. error .-> F
  D -. error .-> F
  F --> G["Failure"]
```
