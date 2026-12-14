-- 00 Índices nas chaves usadas nos JOINs
CREATE UNIQUE INDEX IF NOT EXISTS ix_orders ON orders (order_id);
CREATE INDEX IF NOT EXISTS ix_orders_cliente ON orders (customer_id);
CREATE UNIQUE INDEX IF NOT EXISTS ix_customers ON customers (customer_id);
CREATE INDEX IF NOT EXISTS ix_items ON order_items (order_id);
CREATE UNIQUE INDEX IF NOT EXISTS ix_products ON products (product_id);
CREATE UNIQUE INDEX IF NOT EXISTS ix_sellers ON sellers (seller_id);
CREATE INDEX IF NOT EXISTS ix_reviews ON reviews (order_id);
CREATE INDEX IF NOT EXISTS ix_payments ON payments (order_id);
CREATE UNIQUE INDEX IF NOT EXISTS ix_categoria ON category_translation (product_category_name);
