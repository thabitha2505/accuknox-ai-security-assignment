SELECT
    ot.order_id,
    c.name AS customer,
    ot.status,
    date(ot.ordered_at) AS order_date,
    ot.total_items,
    ROUND(ot.total_amount, 2) AS total_amount
FROM order_totals ot
JOIN customers c ON c.id = ot.customer_id
ORDER BY ot.ordered_at;

SELECT
    c.name AS customer,
    c.city,
    COUNT(ot.order_id) AS orders,
    ROUND(COALESCE(SUM(ot.total_amount), 0), 2) AS total_spent
FROM customers c
LEFT JOIN order_totals ot
       ON ot.customer_id = c.id
      AND ot.status <> 'cancelled'
GROUP BY c.id
ORDER BY total_spent DESC;

SELECT
    p.name AS product,
    p.category,
    SUM(oi.quantity) AS units_sold,
    ROUND(SUM(oi.quantity * oi.unit_price), 2) AS revenue
FROM order_items oi
JOIN products p ON p.id = oi.product_id
JOIN orders o   ON o.id = oi.order_id
WHERE o.status <> 'cancelled'
GROUP BY p.id
ORDER BY units_sold DESC
LIMIT 3;

SELECT
    strftime('%Y-%m', ordered_at) AS month,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(total_amount), 2) AS revenue
FROM order_totals
WHERE status = 'delivered'
GROUP BY month
ORDER BY month;

SELECT
    p.category,
    COUNT(DISTINCT oi.order_id) AS orders,
    ROUND(SUM(oi.quantity * oi.unit_price), 2) AS revenue
FROM order_items oi
JOIN products p ON p.id = oi.product_id
JOIN orders o   ON o.id = oi.order_id
WHERE o.status <> 'cancelled'
GROUP BY p.category
HAVING revenue > 5000
ORDER BY revenue DESC;

WITH customer_spend AS (
    SELECT customer_id, SUM(total_amount) AS spent
    FROM order_totals
    WHERE status <> 'cancelled'
    GROUP BY customer_id
)
SELECT
    c.name AS customer,
    ROUND(cs.spent, 2) AS total_spent
FROM customer_spend cs
JOIN customers c ON c.id = cs.customer_id
WHERE cs.spent > (SELECT AVG(spent) FROM customer_spend)
ORDER BY cs.spent DESC;

SELECT
    p.name AS product,
    p.stock,
    COALESCE((
        SELECT SUM(oi.quantity)
        FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        WHERE oi.product_id = p.id
          AND o.status IN ('pending', 'shipped')
    ), 0) AS units_on_open_orders
FROM products p
WHERE p.stock < 10
ORDER BY p.stock;