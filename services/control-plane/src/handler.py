import json
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List
from urllib.parse import urlparse

import boto3


RUNS_TABLE_NAME = os.getenv("RUNS_TABLE_NAME", "")
CURATED_PREFIX = os.getenv("CURATED_PREFIX", "mysql-backup-lake")
MANIFEST_PREFIX = os.getenv("MANIFEST_PREFIX", "mysql-backup-manifests")

dynamodb = boto3.resource("dynamodb")
s3_client = boto3.client("s3")

TABLE_NAME_RE = re.compile(r"^[a-zA-Z0-9_]+$")


class ControlPlaneValidationError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _validate_date(value: str) -> None:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ControlPlaneValidationError(
            "INVALID_BACKUP_DATE",
            "backup_date must use YYYY-MM-DD format",
        ) from exc


def _parse_s3_uri(uri: str) -> tuple[str, str]:
    parsed = urlparse(uri)
    if parsed.scheme != "s3" or not parsed.netloc or not parsed.path:
        raise ControlPlaneValidationError(
            "INVALID_S3_URI",
            "s3_input_uri must be a valid s3:// URI",
        )
    return parsed.netloc, parsed.path.lstrip("/")


def _validate_tenant(value: str) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-_]{1,63}", value):
        raise ControlPlaneValidationError(
            "INVALID_TENANT",
            "tenant must match [a-z0-9-_] and be 2-64 chars",
        )


def _normalize_table_include_list(value: Any) -> List[str]:
    if value in (None, []):
        return []
    if not isinstance(value, list):
        raise ControlPlaneValidationError(
            "INVALID_TABLE_INCLUDE_LIST",
            "table_include_list must be a list of table names",
        )

    normalized: List[str] = []
    seen = set()
    for item in value:
        if not isinstance(item, str):
            raise ControlPlaneValidationError(
                "INVALID_TABLE_INCLUDE_LIST",
                "table_include_list must contain only strings",
            )
        table_name = item.strip()
        if not table_name or not TABLE_NAME_RE.fullmatch(table_name):
            raise ControlPlaneValidationError(
                "INVALID_TABLE_NAME",
                "table_include_list contains an invalid table name",
            )
        if table_name not in seen:
            normalized.append(table_name)
            seen.add(table_name)
    return normalized


def _head_object(bucket: str, key: str) -> Dict[str, Any]:
    try:
        return s3_client.head_object(Bucket=bucket, Key=key)
    except s3_client.exceptions.NoSuchKey as exc:
        raise ControlPlaneValidationError(
            "S3_OBJECT_NOT_FOUND",
            "input object was not found in S3",
        ) from exc
    except Exception as exc:
        error_code = getattr(exc, "response", {}).get("Error", {}).get("Code")
        if error_code in {"404", "NoSuchKey", "NotFound"}:
            raise ControlPlaneValidationError(
                "S3_OBJECT_NOT_FOUND",
                "input object was not found in S3",
            ) from exc
        raise


def _build_run_id() -> str:
    return "run-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def _save_run(item: Dict[str, Any]) -> None:
    if not RUNS_TABLE_NAME:
        return
    table = dynamodb.Table(RUNS_TABLE_NAME)
    table.put_item(Item=item)


def validate_and_register(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    required = ["s3_input_uri", "tenant", "backup_date"]
    missing = [name for name in required if not event.get(name)]
    if missing:
        raise ControlPlaneValidationError(
            "MISSING_REQUIRED_FIELDS",
            f"missing required fields: {', '.join(missing)}",
        )

    s3_input_uri = event["s3_input_uri"]
    tenant = event["tenant"]
    backup_date = event["backup_date"]
    table_include_list = _normalize_table_include_list(
        event.get("table_include_list", [])
    )
    force_reprocess = bool(event.get("force_reprocess", False))
    requested_by = event.get("requested_by", "unknown")

    if not s3_input_uri.endswith(".sql.gz"):
        raise ControlPlaneValidationError(
            "INVALID_INPUT_EXTENSION",
            "s3_input_uri must end with .sql.gz",
        )
    _validate_tenant(tenant)
    _validate_date(backup_date)

    bucket, key = _parse_s3_uri(s3_input_uri)
    metadata = _head_object(bucket, key)
    if metadata.get("ContentLength", 0) <= 0:
        raise ControlPlaneValidationError(
            "EMPTY_INPUT_OBJECT",
            "input object must not be empty",
        )

    run_id = _build_run_id()
    output_prefix = f"{CURATED_PREFIX}/"
    manifest_prefix = (
        f"{MANIFEST_PREFIX}/tenant={tenant}/backup_date={backup_date}/run_id={run_id}/"
    )
    now = datetime.now(timezone.utc).isoformat()

    run_record = {
        "run_id": run_id,
        "status": "STARTED",
        "tenant": tenant,
        "backup_date": backup_date,
        "s3_input_uri": s3_input_uri,
        "source_bucket": bucket,
        "source_key": key,
        "source_size_bytes": metadata["ContentLength"],
        "requested_tables": table_include_list,
        "force_reprocess": force_reprocess,
        "requested_by": requested_by,
        "started_at": now,
        "output_prefix": output_prefix,
        "manifest_prefix": manifest_prefix,
    }
    _save_run(run_record)

    return {
        **run_record,
        "source_bucket": bucket,
        "source_key": key,
        "source_size_bytes": metadata["ContentLength"],
    }


def finalize_run(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    run_id = event.get("run_id") or event.get("control_plane", {}).get("run_id")
    if not run_id:
        raise ControlPlaneValidationError(
            "MISSING_RUN_ID",
            "run_id is required for finalize",
        )

    status = event.get("status", "SUCCEEDED")
    finished_at = datetime.now(timezone.utc).isoformat()
    response = {
        "run_id": run_id,
        "status": status,
        "finished_at": finished_at,
    }

    if event.get("error"):
        response["error"] = json.loads(json.dumps(event["error"], default=str))

    if RUNS_TABLE_NAME:
        table = dynamodb.Table(RUNS_TABLE_NAME)
        update_expression = "SET #status = :status, finished_at = :finished_at"
        expression_names = {"#status": "status"}
        expression_values = {
            ":status": status,
            ":finished_at": finished_at,
        }
        if "error" in response:
            update_expression += ", error = :error"
            expression_values[":error"] = response["error"]
        table.update_item(
            Key={"run_id": run_id},
            UpdateExpression=update_expression,
            ExpressionAttributeNames=expression_names,
            ExpressionAttributeValues=expression_values,
        )

    return response
