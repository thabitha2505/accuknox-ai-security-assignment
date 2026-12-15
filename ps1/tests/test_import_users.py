import sqlite3
import sys
from pathlib import Path

import pytest

Q3_DIR = Path(__file__).resolve().parents[1] / "q3_csv_import"
sys.path.insert(0, str(Q3_DIR))

import import_users as iu


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    iu.init_db(c)
    yield c
    c.close()


def write_csv(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "users.csv"
    p.write_text(text, encoding="utf-8")
    return p


def test_sample_file(conn):
    report = iu.import_csv(Q3_DIR / "users.csv", conn)
    assert report.total == 12
    assert report.inserted == 8
    assert len(report.invalid) == 3 
    assert len(report.duplicates) == 1  


def test_reimport_inserts_nothing(conn):
    iu.import_csv(Q3_DIR / "users.csv", conn)
    second = iu.import_csv(Q3_DIR / "users.csv", conn)
    assert second.inserted == 0
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 8


def test_email_is_trimmed_and_lowercased(conn, tmp_path):
    path = write_csv(tmp_path, "name,email\nKarthik,  Karthik.S@Example.COM  \n")
    iu.import_csv(path, conn)
    assert conn.execute("SELECT email FROM users").fetchone()[0] == "karthik.s@example.com"


@pytest.mark.parametrize("bad_name", ["=1+1", "+SUM(A1)", "-2", "@cmd", "   "])
def test_formula_and_blank_names_rejected(conn, tmp_path, bad_name):
    path = write_csv(tmp_path, f'name,email\n"{bad_name}",x@example.com\n')
    report = iu.import_csv(path, conn)
    assert report.inserted == 0
    assert len(report.invalid) == 1


@pytest.mark.parametrize("bad_email", ["plainaddress", "a@b", "a b@example.com", "@example.com"])
def test_invalid_emails_rejected(conn, tmp_path, bad_email):
    path = write_csv(tmp_path, f"name,email\nTest,{bad_email}\n")
    assert len(iu.import_csv(path, conn).invalid) == 1


def test_sql_injection_stored_as_plain_text(conn, tmp_path):
    evil = "Robert'); DROP TABLE users;--"
    path = write_csv(tmp_path, f'name,email\n"{evil}",bobby@example.com\n')
    iu.import_csv(path, conn)
    assert conn.execute("SELECT name FROM users").fetchone()[0] == evil


def test_missing_column_raises(conn, tmp_path):
    path = write_csv(tmp_path, "full_name,mail\nA,a@example.com\n")
    with pytest.raises(ValueError, match="missing column"):
        iu.import_csv(path, conn)


def test_excel_bom_and_header_case(conn, tmp_path):
    path = tmp_path / "bom.csv"
    path.write_text("﻿Name,Email\nAsha,asha@example.com\n", encoding="utf-8")
    assert iu.import_csv(path, conn).inserted == 1


def test_dry_run_writes_nothing(conn):
    report = iu.import_csv(Q3_DIR / "users.csv", conn, dry_run=True)
    assert report.inserted == 0
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0