import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.parser import _split_insert_rows, parse_dump_lines


class ParserTests(unittest.TestCase):
    def test_split_multi_row_insert(self) -> None:
        payload = "(1,'alpha',NULL),(2,'beta, inc','2026-03-24 00:00:00')"
        rows = _split_insert_rows(payload)
        self.assertEqual(rows[0], ["1", "alpha", None])
        self.assertEqual(rows[1], ["2", "beta, inc", "2026-03-24 00:00:00"])

    def test_parse_create_and_insert(self) -> None:
        dump = [
            "CREATE TABLE `employees` (",
            "  `id` int NOT NULL,",
            "  `name` varchar(255) DEFAULT NULL",
            ");",
            "INSERT INTO `employees` VALUES (1,'Ada'),(2,'Grace');",
        ]
        schemas, inserts = parse_dump_lines(dump)
        self.assertEqual(schemas["employees"].columns, ["id", "name"])
        parsed = list(inserts)
        self.assertEqual(parsed[0].table_name, "employees")
        self.assertEqual(parsed[0].rows[1], ["2", "Grace"])


if __name__ == "__main__":
    unittest.main()
