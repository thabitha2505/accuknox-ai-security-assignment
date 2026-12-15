INSERT INTO customers (name, email, city) VALUES
    ('Asha Raman',      'asha.raman@example.com',  'Chennai'),
    ('Rahul Verma',     'rahul.verma@example.com', 'Bengaluru'),
    ('Priya Natarajan', 'priya.n@example.com',     'Coimbatore'),
    ('Karthik S',       'karthik.s@example.com',   'Chennai'),
    ('Divya Menon',     'divya.menon@example.com', 'Kochi');

INSERT INTO products (name, category, price, stock) VALUES
    ('Wireless Mouse',      'Electronics', 799.00,  40),
    ('Mechanical Keyboard', 'Electronics', 3499.00, 8),
    ('USB-C Hub',           'Electronics', 1899.00, 15),
    ('Office Chair',        'Furniture',   6999.00, 5),
    ('Desk Lamp',           'Furniture',   1299.00, 25),
    ('Notebook Pack',       'Stationery',  249.00,  100);

INSERT INTO orders (customer_id, status, ordered_at) VALUES
    (1, 'delivered', '2026-09-05 10:15:00'),
    (2, 'delivered', '2026-09-18 14:40:00'),
    (1, 'delivered', '2026-10-02 09:05:00'),
    (3, 'delivered', '2026-10-11 18:20:00'),
    (4, 'cancelled', '2026-10-20 11:00:00'),
    (2, 'shipped',   '2026-11-03 16:45:00'),
    (3, 'delivered', '2026-11-12 12:30:00'),
    (1, 'pending',   '2026-11-28 08:10:00');

INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES
    (1, 1, 2, 799.00),
    (1, 6, 5, 249.00),
    (2, 2, 1, 3499.00),
    (2, 3, 1, 1899.00),
    (3, 4, 1, 6999.00),
    (4, 5, 2, 1299.00),
    (4, 1, 1, 799.00),
    (5, 2, 1, 3499.00),
    (6, 1, 3, 799.00),
    (6, 6, 10, 249.00),
    (7, 3, 2, 1899.00),
    (7, 2, 1, 3499.00),
    (8, 5, 1, 1299.00),
    (8, 2, 1, 3499.00);