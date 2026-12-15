from __future__ import annotations

import argparse
import csv
import logging
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel, ValidationError, field_validator

DEFAULT_DB = Path(__file__).with_name("users.db")
REQUIRED_COLUMNS = {"name", "email"}
MAX_FILE_BYTES = 10 * 1024 * 1024  

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

log = logging.getLogger("import_users")


class User(BaseModel):
    name: str
    email: str

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name is empty")
        if v.startswith(FORMULA_PREFIXES):
            raise ValueError("name looks like a spreadsheet formula")
        if len(v) > 100:
            raise ValueError("name longer than 100 characters")
        return v

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        v = v.strip().lower()  
        if len(v) > 254 or not EMAIL_RE.match(v):
            raise ValueError(f"invalid email {v!r}")
        return v


@dataclass
class ImportReport:
    total: int = 0
    inserted: int = 0
    duplicates: list[str] = field(default_factory=list)
    invalid: list[str] = field(default_factory=list)


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    imported_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(SCHEMA)
    conn.commit()


def read_users(path: Path, report: ImportReport) -> list[tuple[int, User]]:
    """Return (line_number, User) for every valid row; record problems in report."""
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"{path} is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB")

    valid: list[tuple[int, User]] = []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        headers = {h.strip().lower() for h in (reader.fieldnames or [])}
        missing = REQUIRED_COLUMNS - headers
        if missing:
            raise ValueError(f"CSV is missing column(s): {', '.join(sorted(missing))}")

        for row in reader:
            line = reader.line_num
            report.total += 1
            row = {(k or "").strip().lower(): (v or "") for k, v in row.items()}
            try:
                valid.append((line, User(name=row["name"], email=row["email"])))
            except ValidationError as exc:
                reason = exc.errors()[0]["msg"].removeprefix("Value error, ")
                report.invalid.append(f"line {line}: {reason}")
    return valid


def insert_users(
    conn: sqlite3.Connection, users: list[tuple[int, User]], report: ImportReport
) -> None:
    """Insert all users in ONE transaction. Existing emails are skipped, not overwritten."""
    with conn:  
        for line, user in users:
            cur = conn.execute(
                "INSERT OR IGNORE INTO users (name, email) VALUES (?, ?)",
                (user.name, user.email),
            )
            if cur.rowcount == 1:
                report.inserted += 1
            else:
                report.duplicates.append(f"line {line}: {user.email} already exists")


def import_csv(path: Path, conn: sqlite3.Connection, dry_run: bool = False) -> ImportReport:
    report = ImportReport()
    users = read_users(path, report)
    if not dry_run:
        insert_users(conn, users, report)
    return report


def print_report(report: ImportReport, dry_run: bool) -> None:
    valid = report.total - len(report.invalid)
    print(f"Rows read        : {report.total}")
    print(f"Valid rows       : {valid}")
    if dry_run:
        print("Dry run          : nothing written to the database")
    else:
        print(f"Inserted         : {report.inserted}")
        print(f"Duplicates       : {len(report.duplicates)}")
    print(f"Invalid          : {len(report.invalid)}")
    for msg in report.invalid + report.duplicates:
        print(f"  - {msg}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import users from CSV into SQLite.")
    parser.add_argument("csv_file", type=Path, help="CSV with name,email columns")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite file path")
    parser.add_argument("--dry-run", action="store_true", help="validate only, write nothing")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    with sqlite3.connect(args.db) as conn:
        init_db(conn)
        try:
            report = import_csv(args.csv_file, conn, dry_run=args.dry_run)
        except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
            log.error("import failed: %s", exc)
            return 1
        print_report(report, args.dry_run)

        total = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        print(f"\nUsers now in database: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())