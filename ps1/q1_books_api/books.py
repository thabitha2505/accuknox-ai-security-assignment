from __future__ import annotations

import argparse
import logging
import sqlite3
from datetime import date
from pathlib import Path

import requests
from pydantic import BaseModel, ValidationError, field_validator
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API_URL = "https://openlibrary.org/search.json"
DEFAULT_DB = Path(__file__).with_name("books.db")
REQUEST_TIMEOUT = 10  
MAX_LIMIT = 100  
MAX_QUERY_LEN = 100

log = logging.getLogger("books")

class Book(BaseModel):
    title: str
    author: str = "Unknown"
    year: int | None = None

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title is empty")
        return v[:300]  

    @field_validator("author")
    @classmethod
    def clean_author(cls, v: str) -> str:
        return (v.strip() or "Unknown")[:200]

    @field_validator("year")
    @classmethod
    def year_in_range(cls, v: int | None) -> int | None:
        if v is not None and not (0 < v <= date.today().year):
            raise ValueError(f"implausible year {v}")
        return v


def make_session() -> requests.Session:
    """Session that retries on temporary failures (429 / 5xx) with backoff."""
    retry = Retry(
        total=3,
        backoff_factor=1, 
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "accuknox-assignment/1.0"
    return session


def fetch_books(
    query: str, limit: int, session: requests.Session | None = None
) -> list[dict]:
    """Call the API and return the raw list of book records."""
    query = query.strip()
    if not query or len(query) > MAX_QUERY_LEN:
        raise ValueError(f"query must be 1-{MAX_QUERY_LEN} characters")
    limit = max(1, min(limit, MAX_LIMIT))

    session = session or make_session()
    resp = session.get(
        API_URL,
        params={
            "q": query,
            "limit": limit,
            "fields": "title,author_name,first_publish_year",
        },
        timeout=REQUEST_TIMEOUT,
    )
    resp.raise_for_status()

    payload = resp.json()
    docs = payload.get("docs") if isinstance(payload, dict) else None
    if not isinstance(docs, list):
        raise TypeError("unexpected API response: 'docs' list missing")
    return docs


def parse_books(docs: list[dict]) -> tuple[list[Book], int]:
    """Map raw API records to Book objects. Bad records are skipped, not fatal."""
    books, skipped = [], 0
    for doc in docs:
        authors = doc.get("author_name") or []
        try:
            books.append(
                Book(
                    title=doc.get("title") or "",
                    author=", ".join(authors[:3]) if authors else "Unknown",
                    year=doc.get("first_publish_year"),
                )
            )
        except (ValidationError, TypeError) as exc:
            skipped += 1
            log.warning("skipping record %r: %s", doc.get("title"), exc)
    return books, skipped


SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL,
    author     TEXT    NOT NULL,
    year       INTEGER,
    fetched_at TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (title, author)
);
"""


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(SCHEMA)
    conn.commit()


def save_books(conn: sqlite3.Connection, books: list[Book]) -> int:
    """Insert books, ignoring duplicates (safe to re-run). Returns rows inserted."""
    before = conn.total_changes
    with conn: 
        conn.executemany(
            "INSERT OR IGNORE INTO books (title, author, year) VALUES (?, ?, ?)",
            [(b.title, b.author, b.year) for b in books],
        )
    return conn.total_changes - before


def get_books(conn: sqlite3.Connection) -> list[tuple]:
    return conn.execute(
        "SELECT title, author, year FROM books ORDER BY year IS NULL, year, title"
    ).fetchall()


def _cut(text: str, width: int) -> str:
    return text if len(text) <= width else text[: width - 1] + "…"


def display(rows: list[tuple]) -> None:
    if not rows:
        print("No books stored yet.")
        return
    print(f"{'#':>3}  {'Title':<45}  {'Author':<28}  {'Year':>4}")
    print("-" * 86)
    for i, (title, author, year) in enumerate(rows, 1):
        print(
            f"{i:>3}  {_cut(title, 45):<45}  {_cut(author, 28):<28}  {year or '-':>4}"
        )
    print(f"\n{len(rows)} book(s) in database.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch books from Open Library into SQLite."
    )
    parser.add_argument("--query", default="python programming", help="search text")
    parser.add_argument(
        "--limit", type=int, default=20, help=f"books to fetch (max {MAX_LIMIT})"
    )
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite file path")
    parser.add_argument(
        "--show-only", action="store_true", help="skip fetching, just display"
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    with sqlite3.connect(args.db) as conn:
        init_db(conn)

        if not args.show_only:
            try:
                docs = fetch_books(args.query, args.limit)
            except (requests.RequestException, ValueError) as exc:
                log.error("could not fetch books: %s", exc)
                return 1
            books, skipped = parse_books(docs)
            inserted = save_books(conn, books)
            log.info(
                "fetched %d, valid %d, skipped %d, newly inserted %d",
                len(docs),
                len(books),
                skipped,
                inserted,
            )

        display(get_books(conn))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())