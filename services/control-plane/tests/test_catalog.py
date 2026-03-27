import io
import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

sys.modules.setdefault(
    "boto3",
    SimpleNamespace(
        client=lambda *_args, **_kwargs: SimpleNamespace(),
    ),
)

from src import catalog


class FakeS3Client:
    def __init__(self, manifest_payload):
        self.manifest_payload = manifest_payload

    def get_object(self, Bucket: str, Key: str):
        return {
            "Body": io.BytesIO(json.dumps(self.manifest_payload).encode("utf-8"))
        }


class FakeGlueClient:
    class _EntityNotFound(Exception):
        def __init__(self):
            self.response = {"Error": {"Code": "EntityNotFoundException"}}

    def __init__(self):
        self.tables = {}
        self.partitions = {}
        self.created_tables = []
        self.updated_tables = []
        self.created_partitions = []
        self.updated_partitions = []

    def get_table(self, DatabaseName: str, Name: str):
        if Name not in self.tables:
            raise self._EntityNotFound()
        return {"Table": self.tables[Name]}

    def create_table(self, DatabaseName: str, TableInput):
        self.tables[TableInput["Name"]] = {
            "StorageDescriptor": TableInput["StorageDescriptor"]
        }
        self.created_tables.append((DatabaseName, TableInput))

    def update_table(self, DatabaseName: str, TableInput):
        self.tables[TableInput["Name"]] = {
            "StorageDescriptor": TableInput["StorageDescriptor"]
        }
        self.updated_tables.append((DatabaseName, TableInput))

    def get_partition(self, DatabaseName: str, TableName: str, PartitionValues):
        key = (TableName, tuple(PartitionValues))
        if key not in self.partitions:
            raise self._EntityNotFound()
        return {"Partition": self.partitions[key]}

    def batch_create_partition(self, DatabaseName: str, TableName: str, PartitionInputList):
        partition_input = PartitionInputList[0]
        key = (TableName, tuple(partition_input["Values"]))
        self.partitions[key] = {"StorageDescriptor": partition_input["StorageDescriptor"]}
        self.created_partitions.append((DatabaseName, TableName, PartitionInputList))

    def update_partition(
        self,
        DatabaseName: str,
        TableName: str,
        PartitionValueList,
        PartitionInput,
    ):
        key = (TableName, tuple(PartitionValueList))
        self.partitions[key] = {"StorageDescriptor": PartitionInput["StorageDescriptor"]}
        self.updated_partitions.append(
            (DatabaseName, TableName, PartitionValueList, PartitionInput)
        )


class GlueCatalogRegistrationTests(unittest.TestCase):
    def setUp(self) -> None:
        catalog.CURATED_BUCKET_NAME = "rds-backup-analytics-dev-curated"
        catalog.GLUE_DATABASE_NAME = "mysql_backup_lake"

    def test_register_glue_catalog_creates_table_and_partition(self) -> None:
        manifest = {
            "table_schemas": {
                "employees": {
                    "columns": [
                        {"name": "id", "type": "string"},
                        {"name": "name", "type": "string"},
                    ],
                    "partition_keys": [
                        {"name": "tenant", "type": "string"},
                        {"name": "backup_date", "type": "date"},
                    ],
                    "table_s3_prefix": "s3://bucket/mysql-backup-lake/table_name=employees/",
                    "partition_s3_prefix": "s3://bucket/mysql-backup-lake/table_name=employees/tenant=evolbe/backup_date=2026-03-25/run_id=run-123/",
                    "row_count": 346,
                }
            }
        }
        fake_glue = FakeGlueClient()
        with patch.object(catalog, "s3_client", FakeS3Client(manifest)), patch.object(
            catalog, "glue_client", fake_glue
        ):
            result = catalog.register_glue_catalog(
                {
                    "run_id": "run-123",
                    "tenant": "evolbe",
                    "backup_date": "2026-03-25",
                    "manifest_prefix": "mysql-backup-manifests/tenant=evolbe/backup_date=2026-03-25/run_id=run-123/",
                },
                None,
            )

        self.assertEqual(result["registered_tables"], ["employees"])
        self.assertEqual(len(fake_glue.created_tables), 1)
        self.assertEqual(len(fake_glue.created_partitions), 1)

    def test_register_glue_catalog_merges_columns_when_table_exists(self) -> None:
        manifest = {
            "table_schemas": {
                "employees": {
                    "columns": [
                        {"name": "id", "type": "string"},
                        {"name": "name", "type": "string"},
                        {"name": "email", "type": "string"},
                    ],
                    "partition_keys": [
                        {"name": "tenant", "type": "string"},
                        {"name": "backup_date", "type": "date"},
                    ],
                    "table_s3_prefix": "s3://bucket/mysql-backup-lake/table_name=employees/",
                    "partition_s3_prefix": "s3://bucket/mysql-backup-lake/table_name=employees/tenant=evolbe/backup_date=2026-03-25/run_id=run-123/",
                    "row_count": 346,
                }
            }
        }
        fake_glue = FakeGlueClient()
        fake_glue.tables["employees"] = {
            "StorageDescriptor": {
                "Columns": [
                    {"Name": "id", "Type": "string"},
                    {"Name": "legacy_column", "Type": "string"},
                ]
            }
        }
        with patch.object(catalog, "s3_client", FakeS3Client(manifest)), patch.object(
            catalog, "glue_client", fake_glue
        ):
            result = catalog.register_glue_catalog(
                {
                    "run_id": "run-123",
                    "tenant": "evolbe",
                    "backup_date": "2026-03-25",
                    "manifest_prefix": "mysql-backup-manifests/tenant=evolbe/backup_date=2026-03-25/run_id=run-123/",
                },
                None,
            )

        updated_columns = fake_glue.updated_tables[0][1]["StorageDescriptor"]["Columns"]
        self.assertEqual(result["registered_tables"], ["employees"])
        self.assertEqual([column["Name"] for column in updated_columns], ["id", "legacy_column", "name", "email"])

    def test_register_glue_catalog_requires_table_schemas(self) -> None:
        with patch.object(catalog, "s3_client", FakeS3Client({"status": "SUCCEEDED"})):
            with self.assertRaises(catalog.CatalogRegistrationError) as ctx:
                catalog.register_glue_catalog(
                    {
                        "run_id": "run-123",
                        "tenant": "evolbe",
                        "backup_date": "2026-03-25",
                        "manifest_prefix": "mysql-backup-manifests/tenant=evolbe/backup_date=2026-03-25/run_id=run-123/",
                    },
                    None,
                )

        self.assertEqual(ctx.exception.code, "MISSING_TABLE_SCHEMAS")


if __name__ == "__main__":
    unittest.main()
