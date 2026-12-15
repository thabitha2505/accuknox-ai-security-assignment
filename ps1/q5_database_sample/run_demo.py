from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent

QUERY_TITLES = [
    "1. All orders with customer and order total",
    "2. Total spent per customer, cancelled orders excluded (all customers shown)",
    "3. Top 3 best-selling products",
    "4. Monthly revenue from delivered orders",
    "5. Categories with revenue above 5000",
    "6. Customers who spent more than the average customer",
    "7. Low-stock products and units still on open orders",
]


class OrderError(Exception):
    """Raised when an order cannot be placed; the transaction is rolled back."""


def connect(db_path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def setup(conn: sqlite3.Connection) -> None:
    conn.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
    conn.executescript((HERE / "seed.sql").read_text(encoding="utf-8"))


def load_queries() -> list[str]:
    """Split queries.sql into individual statements."""
    statements, current = [], ""
    for line in (HERE / "queries.sql").read_text(encoding="utf-8").splitlines(keepends=True):
        current += line
        if sqlite3.complete_statement(current):
            statements.append(current.strip())
            current = ""
    return statements


def place_order(conn: sqlite3.Connection, customer_id: int, items: dict[int, int]) -> int:
    """
    Create an order for {product_id: quantity}.
    Everything happens in one transaction: if any product is missing or out of
    stock, nothing is saved and stock is not changed.
    """
    if not items or any(qty <= 0 for qty in items.values()):
        raise OrderError("order must contain at least one item with quantity > 0")

    with conn:
        if conn.execute("SELECT 1 FROM customers WHERE id = ?", (customer_id,)).fetchone() is None:
            raise OrderError(f"customer {customer_id} does not exist")

        order_id = conn.execute(
            "INSERT INTO orders (customer_id) VALUES (?)", (customer_id,)
        ).lastrowid

        for product_id, qty in items.items():
            row = conn.execute(
                "SELECT name, price FROM products WHERE id = ?", (product_id,)
            ).fetchone()
            if row is None:
                raise OrderError(f"product {product_id} does not exist")
            name, price = row

            updated = conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                (qty, product_id, qty),
            ).rowcount
            if updated == 0:
                raise OrderError(f"not enough stock for {name}")

            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
                "VALUES (?, ?, ?, ?)",
                (order_id, product_id, qty, price),
            )
    return order_id


def print_table(cursor: sqlite3.Cursor) -> None:
    headers = [d[0] for d in cursor.description]
    rows = cursor.fetchall()
    widths = [
        max(len(str(h)), *(len(str(r[i])) for r in rows)) if rows else len(h)
        for i, h in enumerate(headers)
    ]
    print("  ".join(str(h).ljust(w) for h, w in zip(headers, widths, strict=True)))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print("  ".join(str(v).ljust(w) for v, w in zip(r, widths, strict=True)))
    print()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the database sample.")
    parser.add_argument("--db", default=":memory:", help="SQLite file (default: in memory)")
    args = parser.parse_args(argv)

    if args.db != ":memory:":
        Path(args.db).unlink(missing_ok=True)  

    conn = connect(args.db)
    setup(conn)

    for title, sql in zip(QUERY_TITLES, load_queries(), strict=True):
        print(f"=== {title} ===")
        print_table(conn.execute(sql))

    print("=== 8. Transaction demo ===")
    order_id = place_order(conn, customer_id=4, items={1: 2, 5: 1})
    print(f"Order {order_id} placed for Karthik (2 x Wireless Mouse, 1 x Desk Lamp).")

    stock_before = conn.execute("SELECT stock FROM products WHERE id = 1").fetchone()[0]
    try:
        place_order(conn, customer_id=5, items={1: 1, 4: 50})
    except OrderError as exc:
        print(f"Second order rejected: {exc}.")
    stock_after = conn.execute("SELECT stock FROM products WHERE id = 1").fetchone()[0]
    print(f"Wireless Mouse stock before: {stock_before}, after: {stock_after} (rolled back)")

    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())