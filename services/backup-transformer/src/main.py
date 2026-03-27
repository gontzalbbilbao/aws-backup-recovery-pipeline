import gzip
import json
import os
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, Iterable, List, Optional

import boto3

from parser import DumpParserError, TableSchema, parse_dump_lines
from writer import rows_to_table, summarize_counts, write_parquet_to_local_file


s3_client = boto3.client("s3")


class TransformerError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _parse_s3_uri(uri: str) -> tuple[str, str]:
    if not uri.startswith("s3://"):
        raise TransformerError("INVALID_S3_URI", "Expected S3 URI")
    bucket_key = uri.replace("s3://", "", 1)
    bucket, key = bucket_key.split("/", 1)
    return bucket, key


def _iter_dump_lines(bucket: str, key: str) -> Iterable[str]:
    response = s3_client.get_object(Bucket=bucket, Key=key)
    body = response["Body"]
    try:
        with gzip.GzipFile(fileobj=body) as gzip_stream:
            for raw_line in gzip_stream:
                yield raw_line.decode("utf-8", errors="replace")
    except gzip.BadGzipFile as exc:
        raise TransformerError("INVALID_GZIP", "input file is not a valid gzip") from exc


def _upload_file(file_path: str, bucket: str, key: str) -> None:
    s3_client.upload_file(file_path, bucket, key)


def _put_json(bucket: str, key: str, payload: Dict[str, object]) -> None:
    s3_client.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(payload, indent=2).encode("utf-8"),
        ContentType="application/json",
    )


def _build_output_key(
    base_prefix: str,
    table_name: str,
    tenant: str,
    backup_date: str,
    run_id: str,
) -> str:
    return (
        f"{base_prefix}table_name={table_name}/"
        f"tenant={tenant}/backup_date={backup_date}/"
        f"run_id={run_id}/part-0000.snappy.parquet"
    )


def _build_table_root_prefix(base_prefix: str, table_name: str) -> str:
    return f"{base_prefix}table_name={table_name}/"


def _build_partition_prefix(
    base_prefix: str, table_name: str, tenant: str, backup_date: str, run_id: str
) -> str:
    return (
        f"{_build_table_root_prefix(base_prefix, table_name)}"
        f"tenant={tenant}/backup_date={backup_date}/run_id={run_id}/"
    )


def _normalize_glue_type(_mysql_type: Optional[str]) -> str:
    # MVP choice: prefer robustness over aggressive typing.
    return "string"


def _build_table_schema_payload(
    output_bucket: str,
    output_prefix: str,
    table_name: str,
    tenant: str,
    backup_date: str,
    run_id: str,
    columns: List[str],
    mysql_types: List[str],
    row_count: int,
) -> Dict[str, object]:
    return {
        "columns": [
            {"name": column_name, "type": _normalize_glue_type(mysql_type)}
            for column_name, mysql_type in zip(columns, mysql_types or [], strict=False)
        ]
        or [{"name": column_name, "type": "string"} for column_name in columns],
        "partition_keys": [
            {"name": "tenant", "type": "string"},
            {"name": "backup_date", "type": "date"},
        ],
        "table_s3_prefix": (
            f"s3://{output_bucket}/{_build_table_root_prefix(output_prefix, table_name)}"
        ),
        "partition_s3_prefix": (
            f"s3://{output_bucket}/"
            f"{_build_partition_prefix(output_prefix, table_name, tenant, backup_date, run_id)}"
        ),
        "row_count": row_count,
    }


def _build_error_key(
    errors_prefix: str, tenant: str, backup_date: str, run_id: str
) -> str:
    return (
        f"{errors_prefix}/tenant={tenant}/backup_date={backup_date}/"
        f"run_id={run_id}/error_report.json"
    )


def _write_error_report(
    output_bucket: str,
    error_key: str,
    payload: Dict[str, object],
    code: str,
    message: str,
    warnings: Optional[List[str]] = None,
) -> None:
    _put_json(
        output_bucket,
        error_key,
        {
            "run_id": payload.get("run_id"),
            "status": "FAILED",
            "error_code": code,
            "error_message": message,
            "tenant": payload.get("tenant"),
            "backup_date": payload.get("backup_date"),
            "s3_input_uri": payload.get("s3_input_uri"),
            "warnings": warnings or [],
            "finished_at": datetime.now(timezone.utc).isoformat(),
        },
    )


def run(payload: Dict[str, object]) -> Dict[str, object]:
    s3_input_uri = str(payload["s3_input_uri"])
    tenant = str(payload["tenant"])
    backup_date = str(payload["backup_date"])
    requested_tables = set(
        payload.get("requested_tables") or payload.get("table_include_list") or []
    )
    run_id = str(payload["run_id"])

    output_bucket = os.environ["OUTPUT_BUCKET"]
    output_prefix = str(payload["output_prefix"])
    manifest_prefix = str(payload["manifest_prefix"])
    errors_prefix = os.environ.get("ERRORS_PREFIX", "mysql-backup-errors")
    error_key = _build_error_key(errors_prefix, tenant, backup_date, run_id)

    rows_by_table: Dict[str, List[List[object]]] = defaultdict(list)
    schema_by_table: Dict[str, Dict[str, object]] = {}
    detected_tables = set()
    processed_tables = []
    warnings: List[str] = []
    try:
        source_bucket, source_key = _parse_s3_uri(s3_input_uri)
        schemas, inserts = parse_dump_lines(_iter_dump_lines(source_bucket, source_key))

        for parsed_insert in inserts:
            detected_tables.add(parsed_insert.table_name)
            if requested_tables and parsed_insert.table_name not in requested_tables:
                continue
            rows_by_table[parsed_insert.table_name].extend(parsed_insert.rows)

        if requested_tables:
            missing_tables = sorted(requested_tables - detected_tables)
            if missing_tables:
                warnings.append(
                    "Requested tables not found in dump: " + ", ".join(missing_tables)
                )

        with tempfile.TemporaryDirectory() as temp_dir:
            for table_name, rows in rows_by_table.items():
                if not rows:
                    continue
                schema = schemas.get(table_name, TableSchema(name=table_name))
                columns = schema.columns or [
                    f"col_{index + 1}" for index in range(len(rows[0]))
                ]
                if schema.columns and len(schema.columns) != len(rows[0]):
                    warnings.append(
                        f"Column count mismatch for {table_name}; fallback column names applied"
                    )
                    columns = [f"col_{index + 1}" for index in range(len(rows[0]))]

                table = rows_to_table(rows, columns)
                local_path = os.path.join(temp_dir, f"{table_name}.parquet")
                write_parquet_to_local_file(table, local_path)
                output_key = _build_output_key(
                    output_prefix, table_name, tenant, backup_date, run_id
                )
                _upload_file(local_path, output_bucket, output_key)
                processed_tables.append(table_name)
                schema_by_table[table_name] = _build_table_schema_payload(
                    output_bucket=output_bucket,
                    output_prefix=output_prefix,
                    table_name=table_name,
                    tenant=tenant,
                    backup_date=backup_date,
                    run_id=run_id,
                    columns=columns,
                    mysql_types=schema.mysql_types,
                    row_count=len(rows),
                )

        row_count_by_table = {
            table_name: len(rows) for table_name, rows in rows_by_table.items()
        }
        manifest = {
            "run_id": run_id,
            "status": "SUCCEEDED",
            "s3_input_uri": s3_input_uri,
            "tenant": tenant,
            "backup_date": backup_date,
            "requested_tables": sorted(requested_tables),
            "detected_tables": sorted(detected_tables),
            "processed_tables": sorted(processed_tables),
            "row_count_by_table": summarize_counts(row_count_by_table),
            "output_prefix": f"s3://{output_bucket}/{output_prefix}",
            "table_schemas": {
                table_name: schema_by_table[table_name]
                for table_name in sorted(schema_by_table)
            },
            "started_at": payload.get("started_at"),
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "transformer_version": os.environ.get("TRANSFORMER_VERSION", "0.1.0"),
            "warnings": warnings,
        }
        manifest_key = f"{manifest_prefix}manifest.json"
        _put_json(output_bucket, manifest_key, manifest)

        if warnings:
            _put_json(
                output_bucket,
                error_key,
                {
                    "run_id": run_id,
                    "status": "SUCCEEDED_WITH_WARNINGS",
                    "warnings": warnings,
                    "finished_at": manifest["finished_at"],
                },
            )

        return manifest
    except DumpParserError as exc:
        _write_error_report(output_bucket, error_key, payload, exc.code, str(exc), warnings)
        raise
    except TransformerError as exc:
        _write_error_report(output_bucket, error_key, payload, exc.code, str(exc), warnings)
        raise
    except Exception as exc:
        _write_error_report(
            output_bucket,
            error_key,
            payload,
            "UNEXPECTED_TRANSFORMER_ERROR",
            str(exc),
            warnings,
        )
        raise


if __name__ == "__main__":
    payload = json.loads(os.environ["PIPELINE_PAYLOAD"])
    result = run(payload)
    print(json.dumps(result, indent=2))
