import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "q5_database_sample"))

import run_demo as db


@pytest.fixture
def conn():
    c = db.connect()
    db.setup(c)
    yield c
    c.close()


def stock(conn, product_id):
    return conn.execute("SELECT stock FROM products WHERE id = ?", (product_id,)).fetchone()[0]


def test_every_query_runs(conn):
    queries = db.load_queries()
    assert len(queries) == len(db.QUERY_TITLES)
    for sql in queries:
        conn.execute(sql).fetchall()


def test_spend_per_customer_excludes_cancelled(conn):
    rows = conn.execute(db.load_queries()[1]).fetchall()
    karthik = next(r for r in rows if r[0] == "Karthik S")
    assert karthik[2] == 0
    assert karthik[3] == 0


def test_above_average_customers(conn):
    rows = conn.execute(db.load_queries()[5]).fetchall()
    assert [r[0] for r in rows] == ["Asha Raman"]


def test_place_order_reduces_stock(conn):
    before = stock(conn, 1)
    order_id = db.place_order(conn, 4, {1: 2})
    assert stock(conn, 1) == before - 2
    price = conn.execute(
        "SELECT unit_price FROM order_items WHERE order_id = ?", (order_id,)
    ).fetchone()[0]
    assert price == 799.0


def test_failed_order_rolls_back_everything(conn):
    orders_before = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    mouse_before = stock(conn, 1)
    with pytest.raises(db.OrderError, match="not enough stock"):
        db.place_order(conn, 5, {1: 1, 4: 50})
    assert stock(conn, 1) == mouse_before
    assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == orders_before


@pytest.mark.parametrize(
    ("customer_id", "items", "message"),
    [
        (99, {1: 1}, "customer 99 does not exist"),
        (1, {99: 1}, "product 99 does not exist"),
        (1, {}, "at least one item"),
        (1, {1: 0}, "at least one item"),
    ],
)
def test_invalid_orders_rejected(conn, customer_id, items, message):
    with pytest.raises(db.OrderError, match=message):
        db.place_order(conn, customer_id, items)


def test_constraints_block_bad_data(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE products SET stock = -1 WHERE id = 1")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE orders SET status = 'lost' WHERE id = 1")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO orders (customer_id) VALUES (999)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM customers WHERE id = 1")