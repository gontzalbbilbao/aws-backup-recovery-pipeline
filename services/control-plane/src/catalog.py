import json
import os
from typing import Any, Dict, List

import boto3


CURATED_BUCKET_NAME = os.getenv("CURATED_BUCKET_NAME", "")
GLUE_DATABASE_NAME = os.getenv("GLUE_DATABASE_NAME", "mysql_backup_lake")

s3_client = boto3.client("s3")
glue_client = boto3.client("glue")


class CatalogRegistrationError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _load_manifest(manifest_prefix: str) -> Dict[str, Any]:
    if not CURATED_BUCKET_NAME:
        raise CatalogRegistrationError(
            "MISSING_CURATED_BUCKET",
            "CURATED_BUCKET_NAME environment variable is required",
        )
    manifest_key = f"{manifest_prefix}manifest.json"
    response = s3_client.get_object(Bucket=CURATED_BUCKET_NAME, Key=manifest_key)
    return json.loads(response["Body"].read().decode("utf-8"))


def _is_entity_not_found(exc: Exception) -> bool:
    error_code = getattr(exc, "response", {}).get("Error", {}).get("Code")
    return error_code == "EntityNotFoundException"


def _merge_columns(
    existing_columns: List[Dict[str, str]], desired_columns: List[Dict[str, str]]
) -> List[Dict[str, str]]:
    merged: List[Dict[str, str]] = []
    seen = set()

    for column in existing_columns:
        merged.append({"Name": column["Name"], "Type": column["Type"]})
        seen.add(column["Name"])

    for column in desired_columns:
        name = column["name"]
        if name in seen:
            continue
        merged.append({"Name": name, "Type": column["type"]})
        seen.add(name)

    return merged


def _build_storage_descriptor(
    columns: List[Dict[str, str]], location: str
) -> Dict[str, Any]:
    return {
        "Columns": columns,
        "Location": location,
        "InputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
        "OutputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
        "SerdeInfo": {
            "SerializationLibrary": "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
        },
    }


def _build_table_input(
    table_name: str,
    columns: List[Dict[str, str]],
    partition_keys: List[Dict[str, str]],
    location: str,
) -> Dict[str, Any]:
    return {
        "Name": table_name,
        "TableType": "EXTERNAL_TABLE",
        "Parameters": {
            "classification": "parquet",
            "EXTERNAL": "TRUE",
        },
        "StorageDescriptor": _build_storage_descriptor(columns, location),
        "PartitionKeys": [
            {"Name": key["name"], "Type": key["type"]} for key in partition_keys
        ],
    }


def _upsert_table(
    table_name: str,
    table_schema: Dict[str, Any],
) -> Dict[str, Any]:
    desired_columns = table_schema["columns"]
    partition_keys = table_schema["partition_keys"]
    location = table_schema["table_s3_prefix"]

    try:
        existing_table = glue_client.get_table(
            DatabaseName=GLUE_DATABASE_NAME,
            Name=table_name,
        )["Table"]
        existing_columns = existing_table["StorageDescriptor"]["Columns"]
        merged_columns = _merge_columns(existing_columns, desired_columns)
        glue_client.update_table(
            DatabaseName=GLUE_DATABASE_NAME,
            TableInput=_build_table_input(
                table_name=table_name,
                columns=merged_columns,
                partition_keys=partition_keys,
                location=location,
            ),
        )
        return {"table_name": table_name, "action": "UPDATED"}
    except Exception as exc:
        if not _is_entity_not_found(exc):
            raise

    merged_columns = [
        {"Name": column["name"], "Type": column["type"]} for column in desired_columns
    ]
    glue_client.create_table(
        DatabaseName=GLUE_DATABASE_NAME,
        TableInput=_build_table_input(
            table_name=table_name,
            columns=merged_columns,
            partition_keys=partition_keys,
            location=location,
        ),
    )
    return {"table_name": table_name, "action": "CREATED"}


def _partition_input(
    columns: List[Dict[str, str]], tenant: str, backup_date: str, location: str
) -> Dict[str, Any]:
    return {
        "Values": [tenant, backup_date],
        "StorageDescriptor": _build_storage_descriptor(columns, location),
    }


def _upsert_partition(
    table_name: str,
    table_schema: Dict[str, Any],
    tenant: str,
    backup_date: str,
) -> Dict[str, Any]:
    desired_columns = [
        {"Name": column["name"], "Type": column["type"]}
        for column in table_schema["columns"]
    ]
    location = table_schema["partition_s3_prefix"]
    partition_value_list = [tenant, backup_date]

    try:
        existing_partition = glue_client.get_partition(
            DatabaseName=GLUE_DATABASE_NAME,
            TableName=table_name,
            PartitionValues=partition_value_list,
        )["Partition"]
        existing_columns = existing_partition["StorageDescriptor"]["Columns"]
        merged_columns = _merge_columns(
            existing_columns,
            table_schema["columns"],
        )
        glue_client.update_partition(
            DatabaseName=GLUE_DATABASE_NAME,
            TableName=table_name,
            PartitionValueList=partition_value_list,
            PartitionInput=_partition_input(
                merged_columns, tenant, backup_date, location
            ),
        )
        return {"table_name": table_name, "action": "PARTITION_UPDATED"}
    except Exception as exc:
        if not _is_entity_not_found(exc):
            raise

    glue_client.batch_create_partition(
        DatabaseName=GLUE_DATABASE_NAME,
        TableName=table_name,
        PartitionInputList=[
            _partition_input(desired_columns, tenant, backup_date, location)
        ],
    )
    return {"table_name": table_name, "action": "PARTITION_CREATED"}


def register_glue_catalog(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    required_fields = ["run_id", "tenant", "backup_date", "manifest_prefix"]
    missing_fields = [field for field in required_fields if not event.get(field)]
    if missing_fields:
        raise CatalogRegistrationError(
            "MISSING_REQUIRED_FIELDS",
            f"missing required fields: {', '.join(missing_fields)}",
        )

    manifest = _load_manifest(str(event["manifest_prefix"]))
    table_schemas = manifest.get("table_schemas") or {}
    if not table_schemas:
        raise CatalogRegistrationError(
            "MISSING_TABLE_SCHEMAS",
            "manifest does not contain table_schemas",
        )

    table_results = []
    partition_results = []
    tenant = str(event["tenant"])
    backup_date = str(event["backup_date"])

    for table_name, table_schema in sorted(table_schemas.items()):
        table_results.append(_upsert_table(table_name, table_schema))
        partition_results.append(
            _upsert_partition(table_name, table_schema, tenant, backup_date)
        )

    return {
        "run_id": event["run_id"],
        "status": "SUCCEEDED",
        "database_name": GLUE_DATABASE_NAME,
        "registered_tables": sorted(table_schemas.keys()),
        "table_results": table_results,
        "partition_results": partition_results,
    }
