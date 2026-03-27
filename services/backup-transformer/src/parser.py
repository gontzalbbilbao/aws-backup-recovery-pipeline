import csv
import io
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, Iterator, List, Optional


CREATE_TABLE_RE = re.compile(r"^CREATE TABLE `(?P<table>[^`]+)` \(")
INSERT_RE = re.compile(
    r"^INSERT INTO `(?P<table>[^`]+)` VALUES (?P<values>.+);$",
    re.DOTALL,
)
COLUMN_RE = re.compile(r"^\s*`(?P<column>[^`]+)`\s+(?P<type>[^\s,]+)")


class DumpParserError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass
class TableSchema:
    name: str
    columns: List[str] = field(default_factory=list)
    mysql_types: List[str] = field(default_factory=list)


@dataclass
class ParsedInsert:
    table_name: str
    rows: List[List[Optional[str]]]


def parse_dump_lines(lines: Iterable[str]) -> tuple[Dict[str, TableSchema], List[ParsedInsert]]:
    schemas: Dict[str, TableSchema] = {}
    inserts: List[ParsedInsert] = []
    current_table: Optional[TableSchema] = None
    collecting_create = False

    for statement in _iter_statements(lines):
        line = statement.strip()
        if not line or line.startswith("--") or line.startswith("/*"):
            continue
        if line.startswith("LOCK TABLES") or line.startswith("UNLOCK TABLES"):
            continue

        create_match = CREATE_TABLE_RE.match(line)
        if create_match:
            current_table = TableSchema(name=create_match.group("table"))
            collecting_create = True

        if collecting_create and current_table:
            for statement_line in statement.splitlines()[1:]:
                stripped_line = statement_line.strip()
                if stripped_line.startswith(")"):
                    schemas[current_table.name] = current_table
                    collecting_create = False
                    current_table = None
                    break
                column_match = COLUMN_RE.match(stripped_line)
                if column_match:
                    current_table.columns.append(column_match.group("column"))
                    current_table.mysql_types.append(column_match.group("type"))
            continue

        insert_match = INSERT_RE.match(line)
        if insert_match:
            inserts.append(
                ParsedInsert(
                    table_name=insert_match.group("table"),
                    rows=_split_insert_rows(insert_match.group("values")),
                )
            )

    return schemas, inserts


def _iter_statements(lines: Iterable[str]) -> Iterator[str]:
    buffer: List[str] = []
    for raw_line in lines:
        stripped = raw_line.strip()
        if not stripped:
            continue
        buffer.append(raw_line.rstrip("\n"))
        if stripped.endswith(";"):
            yield "\n".join(buffer)
            buffer = []
    if buffer:
        yield "\n".join(buffer)


def _split_insert_rows(values_payload: str) -> List[List[Optional[str]]]:
    rows: List[List[Optional[str]]] = []
    row_buffer: List[str] = []
    in_string = False
    escape = False
    depth = 0

    for char in values_payload:
        if depth == 0:
            if char == "(":
                depth = 1
                row_buffer = []
            continue

        if escape:
            row_buffer.append(char)
            escape = False
            continue

        if char == "\\" and in_string:
            row_buffer.append(char)
            escape = True
            continue

        if char == "'":
            row_buffer.append(char)
            in_string = not in_string
            continue

        if char == "(" and not in_string:
            depth += 1
            row_buffer.append(char)
            continue

        if char == ")" and not in_string:
            depth -= 1
            if depth == 0:
                rows.append(_parse_csv_row("".join(row_buffer)))
                row_buffer = []
                continue
            row_buffer.append(char)
            continue

        row_buffer.append(char)

    return rows


def _parse_csv_row(row_payload: str) -> List[Optional[str]]:
    try:
        reader = csv.reader(
            io.StringIO(row_payload),
            delimiter=",",
            quotechar="'",
            escapechar="\\",
            strict=True,
        )
        raw_values = next(reader)
    except (csv.Error, StopIteration) as exc:
        raise DumpParserError(
            "FAILED_PARSE",
            "could not parse an INSERT row from the dump",
        ) from exc
    parsed: List[Optional[str]] = []
    for value in raw_values:
        normalized = value.strip()
        if normalized.upper() == "NULL":
            parsed.append(None)
        else:
            parsed.append(normalized)
    return parsed
