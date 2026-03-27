import gzip
import io
import json
import os
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
)

sys.modules.setdefault(
    "boto3",
    types.SimpleNamespace(client=lambda *_args, **_kwargs: types.SimpleNamespace()),
)

from src import main


class FakeS3Client:
    def __init__(self, body_bytes: bytes):
        self.body_bytes = body_bytes
        self.uploads = []
        self.puts = []

    def get_object(self, Bucket: str, Key: str):
        return {"Body": io.BytesIO(self.body_bytes)}

    def upload_file(self, file_path: str, bucket: str, key: str):
        self.uploads.append((file_path, bucket, key))

    def put_object(self, Bucket: str, Key: str, Body: bytes, ContentType: str):
        self.puts.append((Bucket, Key, json.loads(Body.decode("utf-8")), ContentType))


class TransformerMainTests(unittest.TestCase):
    def setUp(self) -> None:
        os.environ["OUTPUT_BUCKET"] = "company-data-curated"
        os.environ["TRANSFORMER_VERSION"] = "test"
        self.temp_root = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "..", ".tmp-tests")
        )
        os.makedirs(self.temp_root, exist_ok=True)

    def _fake_tempdir(self):
        temp_root = self.temp_root

        class _TempDir:
            def __enter__(self_inner):
                return temp_root

            def __exit__(self_inner, exc_type, exc, tb):
                for name in os.listdir(temp_root):
                    try:
                        os.remove(os.path.join(temp_root, name))
                    except FileNotFoundError:
                        pass
                return False

        return _TempDir()

    def test_run_generates_manifest_and_uploads_parquet(self) -> None:
        dump = (
            "CREATE TABLE `employees` (\n"
            "  `id` int NOT NULL,\n"
            "  `name` varchar(255) DEFAULT NULL\n"
            ");\n"
            "INSERT INTO `employees` VALUES (1,'Ada'),(2,'Grace');\n"
        ).encode("utf-8")
        compressed = gzip.compress(dump)
        fake_s3 = FakeS3Client(compressed)
        payload = {
            "s3_input_uri": "s3://raw-bucket/path/backup.sql.gz",
            "tenant": "tous",
            "backup_date": "2026-03-24",
            "run_id": "run-123",
            "output_prefix": "mysql-backup-lake/",
            "manifest_prefix": "mysql-backup-manifests/tenant=tous/backup_date=2026-03-24/run_id=run-123/",
            "requested_tables": ["employees"],
            "started_at": "2026-03-25T10:00:00Z",
        }

        with patch.object(main, "s3_client", fake_s3):
            with patch.object(main, "tempfile", types.SimpleNamespace(TemporaryDirectory=self._fake_tempdir)):
                with patch.object(main, "write_parquet_to_local_file", return_value=None):
                    result = main.run(payload)

        self.assertEqual(result["processed_tables"], ["employees"])
        self.assertEqual(result["row_count_by_table"]["employees"], 2)
        self.assertEqual(len(fake_s3.uploads), 1)
        self.assertEqual(fake_s3.puts[0][2]["run_id"], "run-123")
        self.assertEqual(
            fake_s3.uploads[0][2],
            "mysql-backup-lake/table_name=employees/tenant=tous/backup_date=2026-03-24/run_id=run-123/part-0000.snappy.parquet",
        )
        self.assertEqual(
            result["table_schemas"]["employees"]["table_s3_prefix"],
            "s3://company-data-curated/mysql-backup-lake/table_name=employees/",
        )
        self.assertEqual(
            result["table_schemas"]["employees"]["partition_s3_prefix"],
            "s3://company-data-curated/mysql-backup-lake/table_name=employees/tenant=tous/backup_date=2026-03-24/run_id=run-123/",
        )

    def test_run_generates_warning_for_missing_requested_table(self) -> None:
        dump = (
            "CREATE TABLE `employees` (\n"
            "  `id` int NOT NULL,\n"
            "  `name` varchar(255) DEFAULT NULL\n"
            ");\n"
            "INSERT INTO `employees` VALUES (1,'Ada');\n"
        ).encode("utf-8")
        fake_s3 = FakeS3Client(gzip.compress(dump))
        payload = {
            "s3_input_uri": "s3://raw-bucket/path/backup.sql.gz",
            "tenant": "tous",
            "backup_date": "2026-03-24",
            "run_id": "run-123",
            "output_prefix": "mysql-backup-lake/",
            "manifest_prefix": "mysql-backup-manifests/tenant=tous/backup_date=2026-03-24/run_id=run-123/",
            "requested_tables": ["employees", "absence_establishment"],
            "started_at": "2026-03-25T10:00:00Z",
        }

        with patch.object(main, "s3_client", fake_s3):
            with patch.object(main, "tempfile", types.SimpleNamespace(TemporaryDirectory=self._fake_tempdir)):
                with patch.object(main, "write_parquet_to_local_file", return_value=None):
                    result = main.run(payload)

        self.assertTrue(result["warnings"])
        self.assertEqual(fake_s3.puts[-1][2]["status"], "SUCCEEDED_WITH_WARNINGS")

    def test_run_writes_error_report_for_invalid_gzip(self) -> None:
        fake_s3 = FakeS3Client(b"not-a-gzip")
        payload = {
            "s3_input_uri": "s3://raw-bucket/path/backup.sql.gz",
            "tenant": "tous",
            "backup_date": "2026-03-24",
            "run_id": "run-123",
            "output_prefix": "mysql-backup-lake/",
            "manifest_prefix": "mysql-backup-manifests/tenant=tous/backup_date=2026-03-24/run_id=run-123/",
        }

        with patch.object(main, "s3_client", fake_s3):
            with self.assertRaises(main.TransformerError) as ctx:
                main.run(payload)

        self.assertEqual(ctx.exception.code, "INVALID_GZIP")
        self.assertEqual(fake_s3.puts[0][2]["error_code"], "INVALID_GZIP")
