#!/usr/bin/env python3
"""Static and seeded verification for the Traffic Management System SQL project.

Checks performed without a MySQL server:
  * required repository files, tables, views, procedures, triggers, screenshots
  * original inserted data preservation (optional --original comparison)
  * insertion references, ownership, payment amounts, paid/payment coverage
  * accident, challan, payment, violation, driver, vehicle, officer checks
  * required correction: `Rank` reserved word is backticked
  * GetTotalRevenue and revenue query count only PaymentStatus='Paid'
  * ordered run scripts contain every required source in safe order
  * sqlfluff MySQL parsing errors, when sqlfluff is installed

Optional real database verification:
  python tests/verify_sql.py --mysql --mysql-user root

The optional mode requires an already-running MySQL/MariaDB server and a
mysql/mariadb CLI client. It runs tests/mysql_verification.sql. No password is
stored; use the database client's normal environment/configuration instead.
"""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = REPO_ROOT / "sql"
TESTS_DIR = REPO_ROOT / "tests"

REQUIRED_SQL_FILES = [
    "create_database.sql",
    "create_tables.sql",
    "insert_driver_data.sql",
    "insert_officers_data.sql",
    "insert_vehicle_data.sql",
    "insert_violation_data.sql",
    "insert_traffic_signal.sql",
    "insert_challan_data.sql",
    "insert_payment_data.sql",
    "insert_accident_data.sql",
    "view.sql",
    "procedures.sql",
    "triggers.sql",
    "queries.sql",
    "reset.sql",
    "run.sql",
    "reset_and_run.sql",
    "load_all.sql",
]

REQUIRED_TABLES = [
    "Driver",
    "Officer",
    "Violation",
    "TrafficSignal",
    "Vehicle",
    "Challan",
    "Payment",
    "Accident",
]

REQUIRED_VIEWS = [
    "DriverVehicleView",
    "ChallanReport",
    "PaymentDetails",
    "AccidentReport",
    "PendingChallans",
]

REQUIRED_PROCEDURES = [
    "GetAllDrivers",
    "GetDriverChallans",
    "GetDriverVehicles",
    "GetPaidChallans",
    "GetTotalRevenue",
]

REQUIRED_TRIGGERS = [
    "CheckFineAmount",
    "CheckDOB",
    "DefaultChallanStatus",
    "CheckPaymentAmount",
    "CheckAccidentDate",
]

REQUIRED_SCREENSHOTS = [
    "challan_data.jpeg",
    "driver_data.jpeg",
    "join_query.jpeg",
    "procedure_output.jpeg",
    "tables.jpeg",
    "trigger_output.jpeg",
    "view_output.jpeg",
]

EXPECTED_SCHEMA: dict[str, list[str]] = {
    "Driver": [
        "DriverID",
        "FullName",
        "Gender",
        "DateOfBirth",
        "Phone",
        "Address",
        "LicenseNumber",
        "LicenseIssueDate",
        "LicenseExpiryDate",
    ],
    "Officer": [
        "OfficerID",
        "OfficerName",
        "Rank",
        "Station",
        "Phone",
        "Email",
        "JoiningDate",
    ],
    "Violation": ["ViolationID", "ViolationName", "FineAmount", "Description", "VehicleType"],
    "TrafficSignal": [
        "SignalID",
        "SignalName",
        "Location",
        "Status",
        "InstallationDate",
        "LastMaintenance",
    ],
    "Vehicle": [
        "VehicleID",
        "RegistrationNumber",
        "DriverID",
        "VehicleType",
        "Brand",
        "Model",
        "Color",
        "ManufacturingYear",
        "EngineNumber",
        "ChassisNumber",
    ],
    "Challan": [
        "ChallanID",
        "DriverID",
        "VehicleID",
        "OfficerID",
        "ViolationID",
        "ChallanDate",
        "ChallanTime",
        "Location",
        "Status",
    ],
    "Payment": [
        "PaymentID",
        "ChallanID",
        "Amount",
        "PaymentMethod",
        "PaymentDate",
        "PaymentStatus",
        "TransactionID",
    ],
    "Accident": [
        "AccidentID",
        "VehicleID",
        "DriverID",
        "OfficerID",
        "AccidentDate",
        "AccidentTime",
        "Location",
        "Severity",
        "Description",
    ],
}

FOREIGN_KEYS = [
    ("Vehicle", "DriverID", "Driver", "DriverID"),
    ("Challan", "DriverID", "Driver", "DriverID"),
    ("Challan", "VehicleID", "Vehicle", "VehicleID"),
    ("Challan", "OfficerID", "Officer", "OfficerID"),
    ("Challan", "ViolationID", "Violation", "ViolationID"),
    ("Payment", "ChallanID", "Challan", "ChallanID"),
    ("Accident", "VehicleID", "Vehicle", "VehicleID"),
    ("Accident", "DriverID", "Driver", "DriverID"),
    ("Accident", "OfficerID", "Officer", "OfficerID"),
]

INSERT_FILES = {
    "Driver": "insert_driver_data.sql",
    "Officer": "insert_officers_data.sql",
    "Violation": "insert_violation_data.sql",
    "TrafficSignal": "insert_traffic_signal.sql",
    "Vehicle": "insert_vehicle_data.sql",
    "Challan": "insert_challan_data.sql",
    "Payment": "insert_payment_data.sql",
    "Accident": "insert_accident_data.sql",
}

ID_COLUMNS = {
    "Driver": "DriverID",
    "Officer": "OfficerID",
    "Violation": "ViolationID",
    "TrafficSignal": "SignalID",
    "Vehicle": "VehicleID",
    "Challan": "ChallanID",
    "Payment": "PaymentID",
    "Accident": "AccidentID",
}

EXPECTED_ROW_COUNTS = {
    "Driver": 20,
    "Officer": 10,
    "Violation": 10,
    "TrafficSignal": 5,
    "Vehicle": 20,
    "Challan": 20,
    "Payment": 12,
    "Accident": 10,
}

CHALLAN_STATUSES = {"Pending", "Paid", "Cancelled"}
PAYMENT_STATUSES = {"Paid", "Pending", "Failed"}
PAYMENT_METHODS = {"Cash", "UPI", "Credit Card", "Debit Card", "Net Banking"}
ACCIDENT_SEVERITIES = {"Minor", "Major", "Fatal"}
VEHICLE_TYPES = {"Two Wheeler", "Three Wheeler", "Four Wheeler", "Heavy Vehicle"}
VIOLATION_VEHICLE_TYPES = VEHICLE_TYPES | {"All"}
GENDERS = {"Male", "Female", "Other"}
SIGNAL_STATUSES = {"Working", "Under Maintenance", "Not Working"}

ORDERED_SOURCES = [
    "sql/create_database.sql",
    "sql/create_tables.sql",
    "sql/triggers.sql",
    "sql/insert_driver_data.sql",
    "sql/insert_officers_data.sql",
    "sql/insert_violation_data.sql",
    "sql/insert_traffic_signal.sql",
    "sql/insert_vehicle_data.sql",
    "sql/insert_challan_data.sql",
    "sql/insert_payment_data.sql",
    "sql/insert_accident_data.sql",
    "sql/view.sql",
    "sql/procedures.sql",
]

FORBIDDEN_GENERATED_NAMES = {
    ".DS_Store",
    "Thumbs.db",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".env",
    "secrets",
}
FORBIDDEN_GENERATED_SUFFIXES = {
    ".pyc",
    ".pyo",
    ".pyc",
    ".log",
    ".tmp",
    ".temp",
    ".bak",
    ".backup",
    ".sql~",
    ".sql.bak",
    ".docx~",
}

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"),
    re.compile(r"(?i)(?:api[_-]?key|secret[_-]?key|access[_-]?token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,}"),
    re.compile(r"(?i)(?:password|passwd|pwd)\s*[:=]\s*['\"][^'\"]{4,}['\"]"),
    re.compile(r"(?i)mysql://[^\s:@]+:[^\s@]+@"),
]

@dataclass
class InsertStatement:
    table: str
    columns: list[str]
    rows: list[list[Any]]

@dataclass
class Checker:
    passed: int = 0
    failed: int = 0
    notes: list[str] | None = None
    failures: list[str] | None = None

    def __post_init__(self) -> None:
        self.notes = [] if self.notes is None else self.notes
        self.failures = [] if self.failures is None else self.failures

    def check(self, condition: bool, message: str) -> None:
        if condition:
            self.passed += 1
        else:
            self.failed += 1
            assert self.failures is not None
            self.failures.append(message)

    def note(self, message: str) -> None:
        assert self.notes is not None
        self.notes.append(message)

# ---------------------------------------------------------------------------
# SQL parsing helpers (sufficient for this repository's plain INSERT/VALUES data)
# ---------------------------------------------------------------------------

def strip_sql_comments(text: str) -> str:
    """Remove SQL comments while preserving quoted strings."""
    out: list[str] = []
    i = 0
    in_string = False
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if in_string:
            out.append(ch)
            if ch == "\\" and nxt:
                out.append(nxt)
                i += 2
                continue
            if ch == "'" and nxt == "'":
                out.append(nxt)
                i += 2
                continue
            if ch == "'":
                in_string = False
            i += 1
            continue
        if ch == "'":
            in_string = True
            out.append(ch)
            i += 1
            continue
        if ch == "-" and nxt == "-":
            while i < len(text) and text[i] not in "\r\n":
                i += 1
            continue
        if ch == "#":
            while i < len(text) and text[i] not in "\r\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i + 1 < len(text) and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)

def split_top_level(text: str, delimiter: str = ",") -> list[str]:
    parts: list[str] = []
    current: list[str] = []
    in_string = False
    escape = False
    i = 0
    while i < len(text):
        ch = text[i]
        if in_string:
            current.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == "'" and i + 1 < len(text) and text[i + 1] == "'":
                current.append(text[i + 1])
                i += 1
            elif ch == "'":
                in_string = False
            i += 1
            continue
        if ch == "'":
            in_string = True
            current.append(ch)
            i += 1
            continue
        if ch == delimiter:
            parts.append("".join(current).strip())
            current = []
            i += 1
            continue
        current.append(ch)
        i += 1
    tail = "".join(current).strip()
    if tail:
        parts.append(tail)
    return parts

def extract_value_tuples(text: str) -> list[str]:
    tuples: list[str] = []
    i = 0
    in_string = False
    escape = False
    depth = 0
    start: int | None = None
    while i < len(text):
        ch = text[i]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == "'" and i + 1 < len(text) and text[i + 1] == "'":
                i += 1
            elif ch == "'":
                in_string = False
            i += 1
            continue
        if ch == "'":
            in_string = True
            i += 1
            continue
        if ch == "(":
            if depth == 0:
                start = i + 1
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and start is not None:
                tuples.append(text[start:i])
                start = None
        i += 1
    return tuples

def unquote_sql_string(token: str) -> str:
    inner = token[1:-1]
    result: list[str] = []
    i = 0
    while i < len(inner):
        ch = inner[i]
        if ch == "'" and i + 1 < len(inner) and inner[i + 1] == "'":
            result.append("'")
            i += 2
            continue
        if ch == "\\" and i + 1 < len(inner):
            nxt = inner[i + 1]
            escapes = {"n": "\n", "r": "\r", "t": "\t", "0": "\0", "'": "'", '"': '"', "\\": "\\"}
            result.append(escapes.get(nxt, nxt))
            i += 2
            continue
        result.append(ch)
        i += 1
    return "".join(result)

def parse_value(token: str) -> Any:
    token = token.strip()
    if token.upper() == "NULL":
        return None
    if len(token) >= 2 and token.startswith("'") and token.endswith("'"):
        return unquote_sql_string(token)
    try:
        return int(token)
    except ValueError:
        pass
    try:
        return Decimal(token)
    except InvalidOperation:
        pass
    return token

def extract_inserts(text: str) -> list[InsertStatement]:
    """Extract simple INSERT INTO table(columns) VALUES (...), (...); statements."""
    cleaned = strip_sql_comments(text)
    insert_re = re.compile(
        r"\bINSERT\s+INTO\s+`?([A-Za-z_]\w*)`?\s*\((.*?)\)\s*VALUES\s*(.*?);",
        re.IGNORECASE | re.DOTALL,
    )
    statements: list[InsertStatement] = []
    for match in insert_re.finditer(cleaned):
        table = match.group(1)
        columns = [c.strip().strip("`").strip() for c in split_top_level(match.group(2))]
        rows = [ [parse_value(v) for v in split_top_level(t)] for t in extract_value_tuples(match.group(3)) ]
        statements.append(InsertStatement(table=table, columns=columns, rows=rows))
    return statements

def extract_create_tables(text: str) -> dict[str, list[str]]:
    cleaned = strip_sql_comments(text)
    tables: dict[str, list[str]] = {}
    create_re = re.compile(
        r"\bCREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?\s+`?([A-Za-z_]\w*)`?\s*\((.*?)\n\);",
        re.IGNORECASE | re.DOTALL,
    )
    for match in create_re.finditer(cleaned):
        table = match.group(1)
        body = match.group(2)
        columns: list[str] = []
        for raw_line in body.splitlines():
            line = raw_line.strip().rstrip(",")
            if not line:
                continue
            if re.match(r"(?i)^(FOREIGN|PRIMARY|UNIQUE|KEY|INDEX|CONSTRAINT|CHECK|REFERENCES)\b", line):
                continue
            name_match = re.match(r"`([^`]+)`|([A-Za-z_]\w*)", line)
            if not name_match:
                continue
            columns.append(name_match.group(1) or name_match.group(2) or "")
        tables[table] = columns
    return tables

def normalized_number(value: Any) -> Decimal | Any:
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value))
    if isinstance(value, str):
        try:
            return Decimal(value)
        except InvalidOperation:
            return value
    return value

def rows_equal(a: list[Any], b: list[Any]) -> bool:
    if len(a) != len(b):
        return False
    for left, right in zip(a, b):
        if left == right:
            continue
        if normalized_number(left) == normalized_number(right):
            continue
        return False
    return True

def load_seed_table(sql_root: Path, table: str) -> list[dict[str, Any]]:
    path = sql_root / INSERT_FILES[table]
    text = path.read_text(encoding="utf-8")
    inserts = extract_inserts(text)
    if len(inserts) != 1:
        raise ValueError(f"{path}: expected exactly one INSERT statement, found {len(inserts)}")
    insert = inserts[0]
    id_col = ID_COLUMNS[table]
    result: list[dict[str, Any]] = []
    for index, values in enumerate(insert.rows, start=1):
        if len(values) != len(insert.columns):
            raise ValueError(
                f"{path}: row {index} has {len(values)} values for {len(insert.columns)} columns"
            )
        row = dict(zip(insert.columns, values))
        row.setdefault(id_col, index)
        result.append(row)
    return result

def as_int(value: Any) -> int | None:
    try:
        if value is None or isinstance(value, bool):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None

def money(value: Any) -> Decimal | None:
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, TypeError):
        return None

def get(row: dict[str, Any], key: str) -> Any:
    return row.get(key)

def check_unique(checker: Checker, rows: list[dict[str, Any]], column: str, table: str, nullable: bool = False) -> None:
    seen: dict[Any, int] = {}
    duplicates: list[Any] = []
    for index, row in enumerate(rows, start=1):
        value = row.get(column)
        if value is None and nullable:
            continue
        key = value
        if key in seen:
            duplicates.append(value)
        else:
            seen[key] = index
    checker.check(not duplicates, f"{table}.{column}: duplicate values: {duplicates[:5]}")

def id_set(rows: list[dict[str, Any]], column: str) -> set[int]:
    result: set[int] = set()
    for row in rows:
        value = as_int(row.get(column))
        if value is not None:
            result.add(value)
    return result

def check_reference(
    checker: Checker,
    rows: list[dict[str, Any]],
    column: str,
    referenced_ids: set[int],
    table: str,
    referenced_table: str,
    referenced_column: str,
    id_label: str | None = None,
) -> None:
    missing: list[str] = []
    for index, row in enumerate(rows, start=1):
        value = as_int(row.get(column))
        label = str(row.get(id_label or ID_COLUMNS.get(table, "rowid"), index))
        if value is None or value not in referenced_ids:
            missing.append(f"{label}->{row.get(column)!r}")
    checker.check(
        not missing,
        f"{table}.{column}: references missing {referenced_table}.{referenced_column}: {missing[:8]}",
    )

# ---------------------------------------------------------------------------
# Verification checks
# ---------------------------------------------------------------------------

def check_repo_files(checker: Checker) -> None:
    required_root = [".gitignore", "LICENSE", "README.md", "er_diagram.png"]
    for name in required_root:
        checker.check((REPO_ROOT / name).is_file(), f"missing root file: {name}")

    for name in REQUIRED_SQL_FILES:
        checker.check((SQL_DIR / name).is_file(), f"missing SQL file: sql/{name}")

    checker.check((TESTS_DIR / "verify_sql.py").is_file(), "missing tests/verify_sql.py")
    checker.check((TESTS_DIR / "mysql_verification.sql").is_file(), "missing tests/mysql_verification.sql")

    screenshots = REPO_ROOT / "screenshots"
    checker.check(screenshots.is_dir(), "missing screenshots directory")
    for name in REQUIRED_SCREENSHOTS:
        checker.check((screenshots / name).is_file(), f"missing original screenshot: screenshots/{name}")

    checker.check(not list(REPO_ROOT.rglob("*.docx")), "original .docx check: no .docx files expected")

def check_schema(checker: Checker) -> None:
    create_tables = (SQL_DIR / "create_tables.sql").read_text(encoding="utf-8")
    create_database = (SQL_DIR / "create_database.sql").read_text(encoding="utf-8")
    reset = (SQL_DIR / "reset.sql").read_text(encoding="utf-8")

    checker.check(bool(re.search(r"CREATE\s+DATABASE\s+IF\s+NOT\s+EXISTS\s+TrafficManagementSystem", create_database, re.I)), "create_database.sql must create TrafficManagementSystem safely")
    checker.check(bool(re.search(r"CREATE\s+DATABASE\s+TrafficManagementSystem", reset, re.I)), "reset.sql must recreate TrafficManagementSystem")
    checker.check(bool(re.search(r"DROP\s+DATABASE\s+IF\s+EXISTS\s+TrafficManagementSystem", reset, re.I)), "reset.sql must drop database if exists")

    schemas = extract_create_tables(create_tables)
    checker.check(set(REQUIRED_TABLES).issubset(schemas), f"required tables missing; found {sorted(schemas)}")

    for table, expected_columns in EXPECTED_SCHEMA.items():
        actual = schemas.get(table, [])
        checker.check(actual == expected_columns, f"{table}: columns differ; expected {expected_columns}, got {actual}")
        checker.check(
            bool(re.search(rf"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+{re.escape(table)}\b", create_tables, re.I)),
            f"{table}: CREATE TABLE IF NOT EXISTS missing",
        )

    # Primary key / foreign key declarations.
    pk_checks = {
        "Driver": r"DriverID\s+INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY",
        "Officer": r"OfficerID\s+INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY",
        "Violation": r"ViolationID\s+INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY",
        "TrafficSignal": r"SignalID\s+INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY",
        "Vehicle": r"VehicleID\s+INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY",
        "Challan": r"ChallanID\s+INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY",
        "Payment": r"PaymentID\s+INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY",
        "Accident": r"AccidentID\s+INT\s+AUTO_INCREMENT\s+PRIMARY\s+KEY",
    }
    for table, pattern in pk_checks.items():
        checker.check(bool(re.search(pattern, create_tables, re.I)), f"{table}: primary key declaration missing")

    declared_fks = re.findall(
        r"FOREIGN\s+KEY\s*\(`?(\w+)`?\)\s*REFERENCES\s+`?(\w+)`?\s*\(`?(\w+)`?\)",
        create_tables,
        re.I,
    )
    # Add table names by scanning each CREATE TABLE block individually.
    parsed_fks: list[tuple[str, str, str, str]] = []
    for match in re.finditer(
        r"CREATE\s+TABLE(?:\s+IF\s+NOT\s+EXISTS)?\s+`?(\w+)`?\s*\((.*?)\n\);",
        strip_sql_comments(create_tables),
        re.I | re.S,
    ):
        table = match.group(1)
        body = match.group(2)
        for fk_match in re.finditer(
            r"FOREIGN\s+KEY\s*\(`?(\w+)`?\)\s*REFERENCES\s+`?(\w+)`?\s*\(`?(\w+)`?\)",
            body,
            re.I,
        ):
            parsed_fks.append((table, fk_match.group(1), fk_match.group(2), fk_match.group(3)))

    checker.check(bool(declared_fks), "foreign key declarations must exist")
    for fk in FOREIGN_KEYS:
        checker.check(fk in parsed_fks, f"missing foreign key: {fk}; found {parsed_fks}")
        source_table, source_col, target_table, target_col = fk
        checker.check(source_table in schemas, f"FK source table {source_table} missing")
        checker.check(source_col in schemas.get(source_table, []), f"FK source column {source_table}.{source_col} missing")
        checker.check(target_table in schemas, f"FK target table {target_table} missing")
        checker.check(target_col in schemas.get(target_table, []), f"FK target column {target_table}.{target_col} missing")

    # Referential keys must point at keyed/unique target columns.
    checker.check("Payment" in schemas, "Payment table missing for ChallanID unique check")
    checker.check(bool(re.search(r"ChallanID\s+INT\s+NOT\s+NULL\s+UNIQUE", create_tables, re.I)), "Payment.ChallanID must be NOT NULL UNIQUE")
    checker.check(bool(re.search(r"RegistrationNumber\s+VARCHAR\(20\)\s+UNIQUE\s+NOT\s+NULL", create_tables, re.I)), "Vehicle.RegistrationNumber unique check")

    # MySQL reserved word `Rank` must not appear bare anywhere in shipped SQL.
    checker.check(bool(re.search(r"`Rank`\s+VARCHAR\(50\)\s+NOT\s+NULL", create_tables, re.I)), "Officer.`Rank` reserved word must be backticked")
    for sql_file in SQL_DIR.rglob("*.sql"):
        cleaned = strip_sql_comments(sql_file.read_text(encoding="utf-8"))
        bare_rank = re.search(r"(?<![\w`])Rank(?![\w`])", cleaned)
        checker.check(bare_rank is None, f"{sql_file.relative_to(REPO_ROOT)}: bare reserved word Rank found")

def check_required_objects(checker: Checker) -> None:
    views = (SQL_DIR / "view.sql").read_text(encoding="utf-8")
    procedures = (SQL_DIR / "procedures.sql").read_text(encoding="utf-8")
    triggers = (SQL_DIR / "triggers.sql").read_text(encoding="utf-8")
    queries = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")

    for view in REQUIRED_VIEWS:
        checker.check(
            bool(re.search(rf"CREATE\s+VIEW\s+{view}\s+AS\b", views, re.I)),
            f"missing view: {view}",
        )
        checker.check(bool(re.search(rf"DROP\s+VIEW\s+IF\s+EXISTS\s+.*\b{view}\b", views, re.I)), f"view {view}: DROP VIEW IF EXISTS missing")

    for procedure in REQUIRED_PROCEDURES:
        checker.check(
            bool(re.search(rf"CREATE\s+PROCEDURE\s+{procedure}\s*\(", procedures, re.I)),
            f"missing procedure: {procedure}",
        )
        checker.check(bool(re.search(rf"DROP\s+PROCEDURE\s+IF\s+EXISTS\s+{procedure}\b", procedures, re.I)), f"procedure {procedure}: DROP PROCEDURE IF EXISTS missing")

    for trigger in REQUIRED_TRIGGERS:
        checker.check(bool(re.search(rf"CREATE\s+TRIGGER\s+{trigger}\b", triggers, re.I)), f"missing trigger: {trigger}")
        checker.check(bool(re.search(rf"DROP\s+TRIGGER\s+IF\s+EXISTS\s+{trigger}\b", triggers, re.I)), f"trigger {trigger}: DROP TRIGGER IF EXISTS missing")

    # Original trigger semantics.
    checker.check(bool(re.search(r"BEFORE\s+INSERT\s+ON\s+Violation", triggers, re.I)), "CheckFineAmount must run BEFORE INSERT ON Violation")
    checker.check(bool(re.search(r"NEW\.FineAmount\s*<\s*0", triggers, re.I)), "CheckFineAmount must reject negative FineAmount")
    checker.check(bool(re.search(r"BEFORE\s+INSERT\s+ON\s+Driver", triggers, re.I)), "CheckDOB must run BEFORE INSERT ON Driver")
    checker.check(bool(re.search(r"NEW\.DateOfBirth\s*>\s*CURDATE\(\)", triggers, re.I)), "CheckDOB must reject future DateOfBirth")
    checker.check(bool(re.search(r"BEFORE\s+INSERT\s+ON\s+Challan", triggers, re.I)), "DefaultChallanStatus must run BEFORE INSERT ON Challan")
    checker.check(bool(re.search(r"SET\s+NEW\.Status\s*=\s*'Pending'", triggers, re.I)), "DefaultChallanStatus must set Pending")
    checker.check(bool(re.search(r"BEFORE\s+INSERT\s+ON\s+Payment", triggers, re.I)), "CheckPaymentAmount must run BEFORE INSERT ON Payment")
    checker.check(bool(re.search(r"NEW\.Amount\s*<=\s*0", triggers, re.I)), "CheckPaymentAmount must reject amount <= 0")
    checker.check(bool(re.search(r"BEFORE\s+INSERT\s+ON\s+Accident", triggers, re.I)), "CheckAccidentDate must run BEFORE INSERT ON Accident")
    checker.check(bool(re.search(r"NEW\.AccidentDate\s*>\s*CURDATE\(\)", triggers, re.I)), "CheckAccidentDate must reject future accident dates")

    # Original procedure bodies plus required Paid filtering.
    checker.check(bool(re.search(r"CREATE\s+PROCEDURE\s+GetDriverChallans\s*\(\s*IN\s+p_DriverID\s+INT\s*\)", procedures, re.I)), "GetDriverChallans must accept IN p_DriverID INT")
    checker.check(bool(re.search(r"CREATE\s+PROCEDURE\s+GetDriverVehicles\s*\(\s*IN\s+p_DriverID\s+INT\s*\)", procedures, re.I)), "GetDriverVehicles must accept IN p_DriverID INT")
    checker.check(bool(re.search(r"FROM\s+Challan\s+WHERE\s+DriverID\s*=\s*p_DriverID", procedures, re.I)), "GetDriverChallans body check")
    checker.check(bool(re.search(r"FROM\s+Vehicle\s+WHERE\s+DriverID\s*=\s*p_DriverID", procedures, re.I)), "GetDriverVehicles body check")
    checker.check(bool(re.search(r"FROM\s+Challan\s+WHERE\s+Status\s*=\s*'Paid'", procedures, re.I)), "GetPaidChallans body check")

    total_revenue_match = re.search(
        r"CREATE\s+PROCEDURE\s+GetTotalRevenue\s*\(\s*\).*?BEGIN(.*?)END\s*//",
        procedures,
        re.I | re.S,
    )
    checker.check(total_revenue_match is not None, "GetTotalRevenue body must be present")
    if total_revenue_match:
        body = total_revenue_match.group(1)
        checker.check(bool(re.search(r"SUM\s*\(\s*Amount\s*\)\s+AS\s+TotalRevenue", body, re.I)), "GetTotalRevenue must SUM(Amount) AS TotalRevenue")
        checker.check(bool(re.search(r"FROM\s+Payment", body, re.I)), "GetTotalRevenue must read Payment")
        checker.check(
            bool(re.search(r"PaymentStatus\s*=\s*'Paid'", body, re.I)),
            "GetTotalRevenue must filter PaymentStatus='Paid'",
        )
        checker.check(
            bool(re.search(r"PaymentStatus\s*=\s*'Paid'", body, re.I)) and not re.search(r"PaymentStatus\s*!=|PaymentStatus\s*<>", body, re.I),
            "GetTotalRevenue must not invert Paid filter",
        )

    # Original query collection remains intact; revenue query counts only Paid payments.
    original_query_markers = [
        "SELECT * FROM Driver",
        "SELECT * FROM Officer",
        "SELECT * FROM Vehicle",
        "SELECT * FROM Violation",
        "SELECT * FROM Challan",
        "SELECT * FROM Accident",
        "SELECT * FROM Payment",
        "WHERE Status='Paid'",
        "WHERE Status='Pending'",
        "ORDER BY FullName",
        "ORDER BY ManufacturingYear DESC",
        "ORDER BY JoiningDate",
        "ORDER BY ChallanDate DESC",
        "COUNT(*) AS TotalDrivers",
        "COUNT(*) AS TotalVehicles",
        "AVG(FineAmount)",
        "MAX(FineAmount)",
        "GROUP BY VehicleType",
        "GROUP BY Gender",
        "GROUP BY Status",
        "JOIN Vehicle",
        "JOIN Officer",
    ]
    for marker in original_query_markers:
        checker.check(marker in queries, f"queries.sql missing original query marker: {marker}")

    revenue_query = re.search(
        r"SELECT\s+SUM\s*\(\s*Amount\s*\)\s+AS\s+TotalRevenue\s+FROM\s+Payment\s+WHERE\s+PaymentStatus\s*=\s*'Paid'\s*;",
        queries,
        re.I | re.S,
    )
    checker.check(revenue_query is not None, "revenue query must filter PaymentStatus='Paid'")

    # Ensure no revenue query remains unfiltered.
    unfiltered = re.search(r"SUM\s*\(\s*Amount\s*\)\s+AS\s+TotalRevenue\s+FROM\s+Payment\s*;", queries, re.I)
    checker.check(unfiltered is None, "unfiltered TotalRevenue query still present")

def check_seed_data(checker: Checker, sql_root: Path | None = None) -> None:
    root = SQL_DIR if sql_root is None else sql_root
    data: dict[str, list[dict[str, Any]]] = {}
    for table in REQUIRED_TABLES:
        try:
            data[table] = load_seed_table(root, table)
        except Exception as exc:  # noqa: BLE001 - verification should report parse errors
            checker.check(False, f"failed to parse {INSERT_FILES[table]}: {exc}")
            data[table] = []

    for table, rows in data.items():
        checker.check(len(rows) == EXPECTED_ROW_COUNTS[table], f"{table}: expected {EXPECTED_ROW_COUNTS[table]} seed rows, got {len(rows)}")
        id_col = ID_COLUMNS[table]
        checker.check(len(id_set(rows, id_col)) == len(rows), f"{table}: synthesized/seed {id_col} values are not unique")
        check_unique(checker, rows, id_col, table)

    drivers = data["Driver"]
    officers = data["Officer"]
    violations = data["Violation"]
    signals = data["TrafficSignal"]
    vehicles = data["Vehicle"]
    challans = data["Challan"]
    payments = data["Payment"]
    accidents = data["Accident"]

    driver_ids = id_set(drivers, "DriverID")
    officer_ids = id_set(officers, "OfficerID")
    violation_ids = id_set(violations, "ViolationID")
    vehicle_ids = id_set(vehicles, "VehicleID")
    challan_ids = id_set(challans, "ChallanID")

    driver_by_id = {as_int(d.get("DriverID")): d for d in drivers if as_int(d.get("DriverID")) is not None}
    vehicle_by_id = {as_int(v.get("VehicleID")): v for v in vehicles if as_int(v.get("VehicleID")) is not None}
    violation_by_id = {as_int(v.get("ViolationID")): v for v in violations if as_int(v.get("ViolationID")) is not None}
    challan_by_id = {as_int(c.get("ChallanID")): c for c in challans if as_int(c.get("ChallanID")) is not None}

    # Driver checks + original trigger CheckDOB.
    today = date.today()
    check_unique(checker, drivers, "Phone", "Driver")
    check_unique(checker, drivers, "LicenseNumber", "Driver")
    for driver in drivers:
        driver_id = driver.get("DriverID")
        checker.check(driver.get("FullName") not in (None, ""), f"Driver {driver_id}: FullName required")
        checker.check(driver.get("Gender") in GENDERS, f"Driver {driver_id}: invalid Gender {driver.get('Gender')!r}")
        checker.check(driver.get("Phone") not in (None, ""), f"Driver {driver_id}: Phone required")
        checker.check(driver.get("LicenseNumber") not in (None, ""), f"Driver {driver_id}: LicenseNumber required")
        for date_col in ["DateOfBirth", "LicenseIssueDate", "LicenseExpiryDate"]:
            checker.check(isinstance(driver.get(date_col), str) and re.match(r"^\d{4}-\d{2}-\d{2}$", str(driver.get(date_col))) is not None, f"Driver {driver_id}: {date_col} must be YYYY-MM-DD")
        try:
            dob = date.fromisoformat(str(driver.get("DateOfBirth")))
            checker.check(dob <= today, f"Driver {driver_id}: DateOfBirth in future")
        except ValueError:
            checker.check(False, f"Driver {driver_id}: invalid DateOfBirth")
        try:
            issue = date.fromisoformat(str(driver.get("LicenseIssueDate")))
            expiry = date.fromisoformat(str(driver.get("LicenseExpiryDate")))
            checker.check(expiry >= issue, f"Driver {driver_id}: LicenseExpiryDate before LicenseIssueDate")
        except ValueError:
            checker.check(False, f"Driver {driver_id}: invalid license dates")

    # Officer checks; `Rank` reserved-word column itself is checked in schema.
    check_unique(checker, officers, "Phone", "Officer")
    check_unique(checker, officers, "Email", "Officer", nullable=True)
    for officer in officers:
        officer_id = officer.get("OfficerID")
        checker.check(officer.get("OfficerName") not in (None, ""), f"Officer {officer_id}: OfficerName required")
        checker.check(officer.get("Rank") not in (None, ""), f"Officer {officer_id}: Rank required")
        checker.check(officer.get("Station") not in (None, ""), f"Officer {officer_id}: Station required")
        checker.check(officer.get("JoiningDate") not in (None, ""), f"Officer {officer_id}: JoiningDate required")

    # Violation checks + CheckFineAmount.
    for violation in violations:
        violation_id = violation.get("ViolationID")
        checker.check(violation.get("ViolationName") not in (None, ""), f"Violation {violation_id}: ViolationName required")
        fine = money(violation.get("FineAmount"))
        checker.check(fine is not None and fine >= Decimal("0"), f"Violation {violation_id}: FineAmount cannot be negative")
        checker.check(violation.get("VehicleType", "All") in VIOLATION_VEHICLE_TYPES, f"Violation {violation_id}: invalid VehicleType")

    # TrafficSignal checks.
    for signal in signals:
        signal_id = signal.get("SignalID")
        checker.check(signal.get("Location") not in (None, ""), f"TrafficSignal {signal_id}: Location required")
        checker.check(signal.get("Status", "Working") in SIGNAL_STATUSES, f"TrafficSignal {signal_id}: invalid Status")

    # Vehicle checks + referential keys + uniqueness.
    check_reference(checker, vehicles, "DriverID", driver_ids, "Vehicle", "Driver", "DriverID", "VehicleID")
    for unique_col in ["RegistrationNumber", "EngineNumber", "ChassisNumber"]:
        check_unique(checker, vehicles, unique_col, "Vehicle")
    for vehicle in vehicles:
        vehicle_id = vehicle.get("VehicleID")
        checker.check(vehicle.get("RegistrationNumber") not in (None, ""), f"Vehicle {vehicle_id}: RegistrationNumber required")
        checker.check(vehicle.get("VehicleType") in VEHICLE_TYPES, f"Vehicle {vehicle_id}: invalid VehicleType")
        checker.check(vehicle.get("Brand") not in (None, ""), f"Vehicle {vehicle_id}: Brand required")
        checker.check(vehicle.get("Model") not in (None, ""), f"Vehicle {vehicle_id}: Model required")
        checker.check(vehicle.get("ManufacturingYear") not in (None, ""), f"Vehicle {vehicle_id}: ManufacturingYear required")

    # Challan checks + FKs + original ownership invariant.
    check_reference(checker, challans, "DriverID", driver_ids, "Challan", "Driver", "DriverID", "ChallanID")
    check_reference(checker, challans, "VehicleID", vehicle_ids, "Challan", "Vehicle", "VehicleID", "ChallanID")
    check_reference(checker, challans, "OfficerID", officer_ids, "Challan", "Officer", "OfficerID", "ChallanID")
    check_reference(checker, challans, "ViolationID", violation_ids, "Challan", "Violation", "ViolationID", "ChallanID")
    for challan in challans:
        challan_id = challan.get("ChallanID")
        checker.check(challan.get("DriverID") is not None, f"Challan {challan_id}: DriverID required")
        checker.check(challan.get("VehicleID") is not None, f"Challan {challan_id}: VehicleID required")
        checker.check(challan.get("OfficerID") is not None, f"Challan {challan_id}: OfficerID required")
        checker.check(challan.get("ViolationID") is not None, f"Challan {challan_id}: ViolationID required")
        checker.check(challan.get("ChallanDate") not in (None, ""), f"Challan {challan_id}: ChallanDate required")
        checker.check(challan.get("ChallanTime") not in (None, ""), f"Challan {challan_id}: ChallanTime required")
        checker.check(challan.get("Location") not in (None, ""), f"Challan {challan_id}: Location required")
        checker.check(challan.get("Status", "Pending") in CHALLAN_STATUSES, f"Challan {challan_id}: invalid Status {challan.get('Status')!r}")
        vehicle_id = as_int(challan.get("VehicleID"))
        driver_id = as_int(challan.get("DriverID"))
        if vehicle_id in vehicle_by_id and driver_id is not None:
            checker.check(
                as_int(vehicle_by_id[vehicle_id].get("DriverID")) == driver_id,
                f"Challan {challan_id}: Vehicle.DriverID {vehicle_by_id[vehicle_id].get('DriverID')} != Challan.DriverID {driver_id}",
            )

    # Payment checks + FK + exact payment amount + paid/payment coverage.
    check_reference(checker, payments, "ChallanID", challan_ids, "Payment", "Challan", "ChallanID", "PaymentID")
    check_unique(checker, payments, "ChallanID", "Payment")
    check_unique(checker, payments, "TransactionID", "Payment", nullable=True)
    paid_challan_ids: set[int] = {as_int(c["ChallanID"]) for c in challans if c.get("Status") == "Paid" and as_int(c.get("ChallanID")) is not None}
    paid_payment_challan_ids: set[int] = {as_int(p["ChallanID"]) for p in payments if p.get("PaymentStatus") == "Paid" and as_int(p.get("ChallanID")) is not None}
    payment_challan_ids: set[int] = {as_int(p["ChallanID"]) for p in payments if as_int(p.get("ChallanID")) is not None}

    for payment in payments:
        payment_id = payment.get("PaymentID")
        challan_id = as_int(payment.get("ChallanID"))
        checker.check(payment.get("PaymentStatus", "Pending") in PAYMENT_STATUSES, f"Payment {payment_id}: invalid PaymentStatus")
        checker.check(payment.get("PaymentMethod") in PAYMENT_METHODS, f"Payment {payment_id}: invalid PaymentMethod")
        checker.check(payment.get("PaymentDate") not in (None, ""), f"Payment {payment_id}: PaymentDate required")
        amount = money(payment.get("Amount"))
        checker.check(amount is not None and amount > Decimal("0"), f"Payment {payment_id}: Invalid Payment Amount; Amount must be > 0")
        checker.check(payment.get("TransactionID") in (None, "") or isinstance(payment.get("TransactionID"), str), f"Payment {payment_id}: TransactionID must be text/null")

        if challan_id in challan_by_id:
            challan = challan_by_id[challan_id]
            violation_id = as_int(challan.get("ViolationID"))
            if violation_id in violation_by_id:
                expected_amount = money(violation_by_id[violation_id].get("FineAmount"))
                checker.check(amount == expected_amount, f"Payment {payment_id}: Amount {amount} != FineAmount {expected_amount} for Challan {challan_id}")
            if payment.get("PaymentStatus") == "Paid":
                checker.check(challan.get("Status") == "Paid", f"Payment {payment_id}: PaymentStatus=Paid but Challan {challan_id} Status={challan.get('Status')!r}")

    checker.check(
        paid_challan_ids == paid_payment_challan_ids,
        "paid/payment coverage mismatch: "
        f"Paid challans without Paid payment={sorted(paid_challan_ids - paid_payment_challan_ids)}; "
        f"Paid payments without Paid challan={sorted(paid_payment_challan_ids - paid_challan_ids)}",
    )
    checker.check(
        paid_challan_ids.issubset(payment_challan_ids),
        f"Paid challans without any payment row: {sorted(paid_challan_ids - payment_challan_ids)}",
    )

    # Accident checks + FKs + ownership + original CheckAccidentDate + valid enums.
    check_reference(checker, accidents, "VehicleID", vehicle_ids, "Accident", "Vehicle", "VehicleID", "AccidentID")
    check_reference(checker, accidents, "DriverID", driver_ids, "Accident", "Driver", "DriverID", "AccidentID")
    check_reference(checker, accidents, "OfficerID", officer_ids, "Accident", "Officer", "OfficerID", "AccidentID")
    for accident in accidents:
        accident_id = accident.get("AccidentID")
        checker.check(accident.get("AccidentDate") not in (None, ""), f"Accident {accident_id}: AccidentDate required")
        checker.check(accident.get("AccidentTime") not in (None, ""), f"Accident {accident_id}: AccidentTime required")
        checker.check(accident.get("Location") not in (None, ""), f"Accident {accident_id}: Location required")
        checker.check(accident.get("Severity") in ACCIDENT_SEVERITIES, f"Accident {accident_id}: invalid Severity")
        try:
            accident_date = date.fromisoformat(str(accident.get("AccidentDate")))
            checker.check(accident_date <= today, f"Accident {accident_id}: Future accident date not allowed")
        except ValueError:
            checker.check(False, f"Accident {accident_id}: invalid AccidentDate")
        vehicle_id = as_int(accident.get("VehicleID"))
        driver_id = as_int(accident.get("DriverID"))
        if vehicle_id in vehicle_by_id and driver_id is not None:
            checker.check(
                as_int(vehicle_by_id[vehicle_id].get("DriverID")) == driver_id,
                f"Accident {accident_id}: Vehicle.DriverID {vehicle_by_id[vehicle_id].get('DriverID')} != Accident.DriverID {driver_id}",
            )

def check_runnable_order(checker: Checker) -> None:
    load_all = (SQL_DIR / "load_all.sql").read_text(encoding="utf-8")
    reset_and_run = (SQL_DIR / "reset_and_run.sql").read_text(encoding="utf-8")
    run = (SQL_DIR / "run.sql").read_text(encoding="utf-8")
    reset = (SQL_DIR / "reset.sql").read_text(encoding="utf-8")

    checker.check("SOURCE sql/reset.sql" in reset_and_run, "reset_and_run.sql must source reset.sql")
    checker.check("SOURCE sql/load_all.sql" in reset_and_run, "reset_and_run.sql must source load_all.sql")
    checker.check(reset_and_run.find("SOURCE sql/reset.sql") < reset_and_run.find("SOURCE sql/load_all.sql"), "reset_and_run.sql order check")
    checker.check("SOURCE sql/reset_and_run.sql" in run, "run.sql must source reset_and_run.sql")

    source_positions: list[int] = []
    for source in ORDERED_SOURCES:
        source_line = f"SOURCE {source}"
        checker.check(source_line in load_all, f"load_all.sql missing {source_line}")
        source_positions.append(load_all.find(source_line))
    checker.check(all(pos >= 0 for pos in source_positions), "all ordered sources must be present")
    checker.check(source_positions == sorted(source_positions), f"load_all.sql source order wrong: {source_positions}")
    checker.check(bool(re.search(r"DROP\s+DATABASE\s+IF\s+EXISTS", reset, re.I)), "reset.sql must be re-runnable")

def check_original_preservation(checker: Checker, original_root: Path) -> None:
    original_sql = original_root / "sql"
    output_sql = SQL_DIR
    checker.check(original_root.is_dir(), f"original repo not found: {original_root}")
    if not original_root.is_dir():
        return

    for table, insert_file in INSERT_FILES.items():
        original_path = original_sql / insert_file
        output_path = output_sql / insert_file
        checker.check(original_path.is_file(), f"original insert missing: {original_path}")
        checker.check(output_path.is_file(), f"output insert missing: {output_path}")
        if not (original_path.is_file() and output_path.is_file()):
            continue
        try:
            original_inserts = extract_inserts(original_path.read_text(encoding="utf-8"))
            output_inserts = extract_inserts(output_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            checker.check(False, f"failed to compare original inserts for {insert_file}: {exc}")
            continue
        checker.check(len(original_inserts) == len(output_inserts) == 1, f"{insert_file}: insert statement count differs")
        if len(original_inserts) != 1 or len(output_inserts) != 1:
            continue
        original = original_inserts[0]
        output = output_inserts[0]
        checker.check(original.table.lower() == output.table.lower(), f"{insert_file}: table changed {original.table}->{output.table}")
        checker.check([c.strip("`") for c in original.columns] == [c.strip("`") for c in output.columns], f"{insert_file}: inserted columns changed")
        checker.check(len(original.rows) == len(output.rows), f"{insert_file}: row count changed {len(original.rows)}->{len(output.rows)}")
        for row_index, (original_row, output_row) in enumerate(zip(original.rows, output.rows), start=1):
            checker.check(rows_equal(original_row, output_row), f"{insert_file}: row {row_index} changed\n  original={original_row}\n  output={output_row}")

    # Required original files/assets.
    for original_file in [
        "sql/create_database.sql",
        "sql/create_tables.sql",
        "sql/view.sql",
        "sql/procedures.sql",
        "sql/triggers.sql",
        "sql/queries.sql",
        "LICENSE",
        "er_diagram.png",
    ]:
        checker.check((original_root / original_file).exists(), f"original required file missing: {original_file}")

    checker.check(filecmp.cmp(original_root / "er_diagram.png", REPO_ROOT / "er_diagram.png", shallow=False), "er_diagram.png was not preserved byte-for-byte")
    checker.check(filecmp.cmp(original_root / "LICENSE", REPO_ROOT / "LICENSE", shallow=False), "LICENSE was not preserved byte-for-byte")
    for screenshot in REQUIRED_SCREENSHOTS:
        original_shot = original_root / "screenshots" / screenshot
        output_shot = REPO_ROOT / "screenshots" / screenshot
        checker.check(original_shot.is_file(), f"original screenshot missing: {original_shot}")
        if original_shot.is_file() and output_shot.is_file():
            checker.check(filecmp.cmp(original_shot, output_shot, shallow=False), f"screenshot not preserved byte-for-byte: {screenshot}")

    # Original schema tables + columns are preserved; only `Rank` is backticked in shipped SQL.
    original_schema = extract_create_tables((original_sql / "create_tables.sql").read_text(encoding="utf-8"))
    output_schema = extract_create_tables((output_sql / "create_tables.sql").read_text(encoding="utf-8"))
    checker.check(original_schema == output_schema, f"schema tables/columns changed; original={original_schema}; output={output_schema}")

def check_no_generated_artifacts_or_secrets(checker: Checker) -> None:
    for path in REPO_ROOT.rglob("*"):
        rel = path.relative_to(REPO_ROOT)
        if ".git" in rel.parts:
            continue
        if any(part in FORBIDDEN_GENERATED_NAMES for part in rel.parts):
            checker.check(False, f"generated artifact present: {rel}")
            continue
        if path.is_dir():
            continue
        if path.suffix.lower() in FORBIDDEN_GENERATED_SUFFIXES or str(rel).endswith(".sql~"):
            checker.check(False, f"generated artifact present: {rel}")
        if path.name.lower() in {".env", ".env.local", ".env.production", ".env.development"}:
            checker.check(False, f"secret environment file present: {rel}")
        if path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}:
            checker.check(False, f"secret key material file present: {rel}")
        if path.suffix.lower() in {".py", ".sql", ".md", ".txt", ".json", ".yml", ".yaml", ".cfg", ".ini", ".toml"} or path.name in {".gitignore", "LICENSE"}:
            try:
                content = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for pattern in SECRET_PATTERNS:
                if pattern.search(content):
                    checker.check(False, f"possible secret in {rel} matching {pattern.pattern!r}")

def check_docs(checker: Checker) -> None:
    readme_path = REPO_ROOT / "README.md"
    if not readme_path.is_file():
        checker.check(False, "README.md missing; cannot check documentation")
        return
    readme = readme_path.read_text(encoding="utf-8")
    required_sections = [
        "Schema",
        "Setup",
        "Ordered Run",
        "Reset",
        "Verification",
        "Sample Outputs",
        "Screenshots",
        "ER Diagram",
        "Verification Status",
        "Corrections",
        "Limitations",
    ]
    for section in required_sections:
        checker.check(section.lower() in readme.lower(), f"README missing section/content: {section}")

    required_phrases = [
        "DriverVehicleView",
        "ChallanReport",
        "PaymentDetails",
        "AccidentReport",
        "PendingChallans",
        "GetAllDrivers",
        "GetDriverChallans",
        "GetDriverVehicles",
        "GetPaidChallans",
        "GetTotalRevenue",
        "CheckFineAmount",
        "CheckDOB",
        "DefaultChallanStatus",
        "CheckPaymentAmount",
        "CheckAccidentDate",
        "Rank",
        "PaymentStatus",
        "Paid",
        "reset_and_run.sql",
        "load_all.sql",
        "run.sql",
        "reset.sql",
        "mysql_verification.sql",
        "sqlfluff",
        "not verified",
    ]
    for phrase in required_phrases:
        checker.check(phrase.lower() in readme.lower(), f"README missing phrase: {phrase}")

    for screenshot in REQUIRED_SCREENSHOTS:
        checker.check(screenshot in readme, f"README does not reference screenshots/{screenshot}")
    checker.check("er_diagram.png" in readme, "README must reference er_diagram.png")
    checker.check("LICENSE" in readme or "MIT License" in readme, "README must mention LICENSE")

def run_sqlfluff(checker: Checker) -> None:
    executable = shutil.which("sqlfluff")
    if executable is None:
        checker.note("sqlfluff is not installed; skipped sqlfluff MySQL syntax checks")
        return

    sql_files = sorted(str(p) for p in SQL_DIR.rglob("*.sql"))
    verification_sql = TESTS_DIR / "mysql_verification.sql"
    if verification_sql.is_file():
        sql_files.append(str(verification_sql))
    if not sql_files:
        checker.check(False, "no SQL files found for sqlfluff")
        return

    command = [
        executable,
        "lint",
        *sql_files,
        "--dialect",
        "mysql",
        "--format",
        "json",
        "--disable-progress-bar",
    ]
    proc = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    stdout = proc.stdout.strip()
    if not stdout:
        checker.check(False, f"sqlfluff produced no JSON output; stderr={proc.stderr[:1000]}")
        return
    try:
        # Some sqlfluff builds emit warnings before JSON; find the first JSON value.
        json_start = min([pos for pos in [stdout.find("["), stdout.find("{")] if pos >= 0], default=0)
        parsed = json.loads(stdout[json_start:])
    except json.JSONDecodeError as exc:
        checker.check(False, f"could not parse sqlfluff JSON output: {exc}; output={stdout[:1000]}; stderr={proc.stderr[:1000]}")
        return

    if isinstance(parsed, dict):
        files = parsed.get("files", parsed.get("results", []))
    else:
        files = parsed

    parsing_errors: list[str] = []
    for file_result in files:
        filepath = file_result.get("filepath") or file_result.get("filename") or file_result.get("file") or "<unknown>"
        for violation in file_result.get("violations", []):
            code = violation.get("code") or violation.get("name") or violation.get("rule_code") or ""
            name = violation.get("name") or ""
            description = violation.get("description") or violation.get("message") or ""
            if code == "PRS" or name == "PRS" or "unparsable" in str(description).lower() or "unparsable" in str(name).lower():
                line = violation.get("line_no") or violation.get("start_line_no") or violation.get("line") or "?"
                pos = violation.get("line_pos") or violation.get("start_line_pos") or violation.get("pos") or "?"
                parsing_errors.append(f"{filepath}:{line}:{pos}: {code or name}: {description}")

    checker.check(
        not parsing_errors,
        "sqlfluff MySQL parsing errors:\n" + "\n".join(parsing_errors[:30]),
    )
    checker.note(f"sqlfluff {subprocess.run([executable, '--version'], capture_output=True, text=True, check=False).stdout.strip()} MySQL parsing checked {len(sql_files)} SQL files; only PRS/parsing errors counted")
    checker.note("sqlfluff style/lint findings are not treated as SQL syntax correctness failures")

def mysql_cli_available() -> str | None:
    return shutil.which("mysql") or shutil.which("mariadb")

def check_mysql_runtime_available(checker: Checker) -> bool:
    client = mysql_cli_available()
    server_binary = any(shutil.which(name) for name in ["mysqld", "mysqld_safe", "mariadbd", "mariadbd-safe", "mysql.server", "mysql_safe"])
    port_open = False
    try:
        with socket.create_connection(("127.0.0.1", 3306), timeout=0.5):
            port_open = True
    except OSError:
        port_open = False

    if client and port_open:
        checker.note("native MySQL/MariaDB CLI + open port 3306 detected")
        return True

    checker.note("real MySQL/MariaDB runtime not verified: no running native server + client combination found")
    checker.note(f"mysql client={client!r}; mysqld/mariadb server binaries={server_binary}; port 3306 open={port_open}")
    return False

def verify_with_mysql(checker: Checker, user: str, database: str) -> None:
    client = mysql_cli_available()
    if client is None:
        checker.check(False, "--mysql requested but no mysql or mariadb client was found")
        return

    sql_path = TESTS_DIR / "mysql_verification.sql"
    command = [client, f"--user={user}", database, "--batch", "--raw"]
    proc = subprocess.run(
        command,
        cwd=REPO_ROOT,
        input=sql_path.read_text(encoding="utf-8"),
        capture_output=True,
        text=True,
        check=False,
        env=os.environ.copy(),
    )
    if proc.stdout.strip():
        print("\n--- mysql_verification.sql output ---")
        print(proc.stdout.strip())
    if proc.stderr.strip():
        print("\n--- mysql_verification.sql stderr ---")
        print(proc.stderr.strip())
    checker.check(proc.returncode == 0, f"mysql_verification.sql failed with return code {proc.returncode}")

# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Traffic Management System SQL project")
    parser.add_argument("--original", type=Path, help="optional original repository checkout for byte/data preservation checks")
    parser.add_argument("--mysql", action="store_true", help="also run tests/mysql_verification.sql against an already-running server")
    parser.add_argument("--mysql-user", default="root", help="database user for --mysql (default: root)")
    parser.add_argument("--mysql-database", default="TrafficManagementSystem", help="database for --mysql")
    parser.add_argument("--require-sqlfluff", action="store_true", help="fail if sqlfluff is unavailable")
    args = parser.parse_args()

    checker = Checker()

    check_repo_files(checker)
    check_schema(checker)
    check_required_objects(checker)
    check_seed_data(checker)
    check_runnable_order(checker)
    check_no_generated_artifacts_or_secrets(checker)
    check_docs(checker)

    if args.original:
        check_original_preservation(checker, args.original.resolve())

    sqlfluff_executable = shutil.which("sqlfluff")
    if args.require_sqlfluff:
        checker.check(sqlfluff_executable is not None, "sqlfluff requested but not installed")
    if sqlfluff_executable:
        run_sqlfluff(checker)
    else:
        checker.note("sqlfluff not installed; skipped")

    check_mysql_runtime_available(checker)
    if args.mysql:
        verify_with_mysql(checker, args.mysql_user, args.mysql_database)

    print("=" * 72)
    print("Traffic Management System verification")
    print("=" * 72)
    print(f"Repository: {REPO_ROOT}")
    print(f"Checks passed: {checker.passed}")
    print(f"Checks failed: {checker.failed}")

    if checker.failures:
        print("\nFAILURES:")
        for failure in checker.failures:
            print(f" - {failure}")

    if checker.notes:
        print("\nNOTES:")
        for note in checker.notes:
            print(f" - {note}")

    if args.mysql:
        print("\nReal database verification was requested.")
    else:
        print("\nReal MySQL/MariaDB runtime verification: NOT VERIFIED")
        print("Static checks, seeded cross-checks, original preservation (if requested), and sqlfluff parsing are not a substitute for executing against MySQL.")

    return 1 if checker.failed else 0

if __name__ == "__main__":
    raise SystemExit(main())
