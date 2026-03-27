import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

sys.modules.setdefault(
    "boto3",
    SimpleNamespace(
        resource=lambda *_args, **_kwargs: None,
        client=lambda *_args, **_kwargs: SimpleNamespace(exceptions=SimpleNamespace(NoSuchKey=Exception)),
    ),
)

from src import handler


class ControlPlaneHandlerTests(unittest.TestCase):
    def setUp(self) -> None:
        handler.RUNS_TABLE_NAME = ""

    def test_validate_and_register_returns_normalized_contract(self) -> None:
        event = {
            "s3_input_uri": "s3://bucket/path/backup.sql.gz",
            "tenant": "tous",
            "backup_date": "2026-03-24",
            "table_include_list": ["employees", "employees", "absence_establishment"],
            "requested_by": "developer@example.com",
        }

        with patch.object(
            handler, "_head_object", return_value={"ContentLength": 512}
        ), patch.object(handler, "_build_run_id", return_value="run-20260325-120000"):
            result = handler.validate_and_register(event, None)

        self.assertEqual(result["run_id"], "run-20260325-120000")
        self.assertEqual(result["source_bucket"], "bucket")
        self.assertEqual(result["source_key"], "path/backup.sql.gz")
        self.assertEqual(result["requested_tables"], ["employees", "absence_establishment"])

    def test_validate_and_register_rejects_invalid_table_include_list(self) -> None:
        event = {
            "s3_input_uri": "s3://bucket/path/backup.sql.gz",
            "tenant": "tous",
            "backup_date": "2026-03-24",
            "table_include_list": ["employees", "bad-name-with-dash"],
        }

        with self.assertRaises(handler.ControlPlaneValidationError) as ctx:
            handler.validate_and_register(event, None)

        self.assertEqual(ctx.exception.code, "INVALID_TABLE_NAME")

    def test_validate_and_register_rejects_empty_s3_object(self) -> None:
        event = {
            "s3_input_uri": "s3://bucket/path/backup.sql.gz",
            "tenant": "tous",
            "backup_date": "2026-03-24",
        }

        with patch.object(handler, "_head_object", return_value={"ContentLength": 0}):
            with self.assertRaises(handler.ControlPlaneValidationError) as ctx:
                handler.validate_and_register(event, None)

        self.assertEqual(ctx.exception.code, "EMPTY_INPUT_OBJECT")

    def test_finalize_run_returns_final_status(self) -> None:
        result = handler.finalize_run(
            {
                "control_plane": {"run_id": "run-20260325-120000"},
                "status": "SUCCEEDED",
            },
            None,
        )

        self.assertEqual(result["run_id"], "run-20260325-120000")
        self.assertEqual(result["status"], "SUCCEEDED")
        self.assertIn("finished_at", result)

    def test_finalize_run_requires_run_id(self) -> None:
        with self.assertRaises(handler.ControlPlaneValidationError) as ctx:
            handler.finalize_run({}, None)

        self.assertEqual(ctx.exception.code, "MISSING_RUN_ID")


if __name__ == "__main__":
    unittest.main()
