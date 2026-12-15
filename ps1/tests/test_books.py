import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "q1_books_api"))
import books

SAMPLE_DOCS = [
    {
        "title": "Fluent Python",
        "author_name": ["Luciano Ramalho"],
        "first_publish_year": 2015,
    },
    {
        "title": "Future Technology",
        "author_name": ["Alex"],
        "first_publish_year": 2014,
    },
    {"title": "   ", "author_name": ["Nobody"]},  
    {
        "title": "Future Book",
        "author_name": ["X"],
        "first_publish_year": 3000,
    },
    {"title": "No Author Book"}, 
]


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise books.requests.HTTPError(f"{self.status_code}")

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, response):
        self.response, self.calls = response, []

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        return self.response


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    books.init_db(c)
    yield c
    c.close()


def test_fetch_uses_timeout_and_params():
    session = FakeSession(FakeResponse({"docs": SAMPLE_DOCS}))
    docs = books.fetch_books("python", 500, session=session)
    assert len(docs) == 5
    call = session.calls[0]
    assert call["timeout"] == books.REQUEST_TIMEOUT
    assert call["params"]["limit"] == books.MAX_LIMIT


def test_fetch_rejects_bad_payload():
    session = FakeSession(FakeResponse({"unexpected": True}))
    with pytest.raises(TypeError):
        books.fetch_books("python", 10, session=session)


def test_fetch_raises_on_http_error():
    session = FakeSession(FakeResponse({}, status=503))
    with pytest.raises(books.requests.HTTPError):
        books.fetch_books("python", 10, session=session)


@pytest.mark.parametrize("bad_query", ["", "   ", "x" * 101])
def test_fetch_rejects_bad_query(bad_query):
    with pytest.raises(ValueError):
        books.fetch_books(bad_query, 10, session=FakeSession(None))


def test_parse_skips_invalid_records():
    parsed, skipped = books.parse_books(SAMPLE_DOCS)
    assert skipped == 2
    assert [b.title for b in parsed] == [
        "Fluent Python",
        "Future Technology",
        "No Author Book",
    ]
    assert parsed[2].author == "Unknown"


def test_save_is_idempotent(conn):
    parsed, _ = books.parse_books(SAMPLE_DOCS)
    assert books.save_books(conn, parsed) == 3
    assert books.save_books(conn, parsed) == 0
    assert len(books.get_books(conn)) == 3


def test_sql_injection_text_is_stored_as_plain_data(conn):
    evil = books.Book(title="x'); DROP TABLE books; --", author="attacker", year=2020)
    books.save_books(conn, [evil])
    rows = books.get_books(conn)
    assert rows == [
        ("x'); DROP TABLE books; --", "attacker", 2020)
    ]


def test_display_empty(capsys):
    books.display([])
    assert "No books stored yet." in capsys.readouterr().out