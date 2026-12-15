# Q5 – Database sample

A small online-store database: customers, products, orders and order items.
It shows the kind of database work I do day to day: designing tables with the
right constraints, writing reporting queries, and keeping order placement safe
with a transaction.

My production database work (PostgreSQL with TypeORM) is client code under NDA,
so this sample rebuilds the same patterns with fake data. It uses SQLite so it
runs with no setup; the SQL is standard and works in PostgreSQL with minor changes
(`AUTOINCREMENT` → `SERIAL`, `strftime` → `to_char`).

## How to run

```bash
python ps1/q5_database_sample/run_demo.py
```

No extra packages are needed. It builds a fresh in-memory database, loads the
sample data, prints the result of each query and then runs the transaction demo.

## Files

| File | What it contains |
|---|---|
| `schema.sql` | 4 tables, foreign keys, CHECK and UNIQUE constraints, indexes, and an `order_totals` view |
| `seed.sql` | sample data: 5 customers, 6 products, 8 orders |
| `queries.sql` | 7 reporting queries |
| `run_demo.py` | creates the DB, runs the queries, and `place_order()` – an order placed inside a transaction |

## Schema

```
customers 1 ── * orders 1 ── * order_items * ── 1 products
```

Design choices:
- **Constraints in the database, not only in code:** price must be > 0, stock can't go
  below 0, status must be one of `pending / shipped / delivered / cancelled`, emails are unique.
- **`unit_price` is copied into `order_items`** so old orders keep the price paid,
  even if the product price changes later.
- **Foreign keys:** deleting an order removes its items (`CASCADE`); a customer or
  product that has orders can't be deleted (`RESTRICT`).
- **Indexes** on the foreign keys and on `(status, ordered_at)`, which the reports filter by.
- **`order_totals` view** keeps the "order total" calculation in one place, so the reports reuse it.

## Queries

| # | Question it answers | SQL used |
|---|---|---|
| 1 | All orders with customer and total | JOIN, view |
| 2 | Total spent per customer, including customers with no orders | LEFT JOIN, COALESCE, GROUP BY |
| 3 | Top 3 best-selling products | JOIN, GROUP BY, ORDER BY, LIMIT |
| 4 | Monthly revenue from delivered orders | date grouping with `strftime` |
| 5 | Categories with revenue above 5000 | GROUP BY, HAVING |
| 6 | Customers who spent more than the average | CTE, subquery |
| 7 | Low-stock products and units still on open orders | correlated subquery |

Cancelled orders are left out of all revenue figures.

## Transaction demo

`place_order(conn, customer_id, {product_id: quantity})`:
1. checks the customer and each product exist,
2. reduces stock with `UPDATE ... WHERE stock >= quantity`, so stock can never go negative,
3. saves the order and its items.

All of this runs in **one transaction**. In the demo, the second order asks for 50
office chairs when only 5 are in stock, so the whole order is rolled back – including
the wireless mouse from the same order, whose stock stays unchanged.

All SQL values are passed as parameters (`?`), never put into the SQL text.

## Tests

```bash
pytest -q ps1/tests/test_database_sample.py
```

They check that every query runs, the results are correct, a failed order changes
nothing, invalid orders are rejected, and the constraints block bad data.