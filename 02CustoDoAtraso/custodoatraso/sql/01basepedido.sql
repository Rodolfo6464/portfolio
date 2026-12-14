-- 01 Base do pedido: um registro por pedido entregue, com atraso, nota, cliente, vendedor e categoria principal.
DROP TABLE IF EXISTS itens;
CREATE TEMP TABLE itens AS

  SELECT i.order_id, i.seller_id, i.price, i.freight_value, COALESCE(t.product_category_name_english, p.product_category_name, 'sem categoria') AS categoria,
         ROW_NUMBER() OVER (PARTITION BY i.order_id ORDER BY i.price DESC, i.order_item_id) AS rn   -- item de maior valor
  FROM order_items i
  LEFT JOIN products p USING (product_id)
  LEFT JOIN category_translation t USING (product_category_name);
CREATE INDEX temp.ix_itens ON itens (order_id, rn);

DROP TABLE IF EXISTS base_pedido;
CREATE TABLE base_pedido AS
WITH resumo_itens AS (
  SELECT order_id, COUNT(*) AS itens, SUM(price) AS valor_produtos, SUM(freight_value) AS frete,
         COUNT(DISTINCT seller_id) AS vendedores
  FROM itens GROUP BY order_id
), avaliacao AS (                                   -- uma avaliação por pedido: a respondida por último
  SELECT order_id, review_score,
         ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY review_answer_timestamp DESC, review_id) AS rn
  FROM reviews
)
SELECT o.order_id,
       c.customer_unique_id,
       c.customer_state                                         AS uf_cliente,
       s.seller_state                                           AS uf_vendedor,
       s.seller_state || '>' || c.customer_state                AS rota,
       pi.seller_id,
       pi.categoria,
       ri.itens, ri.vendedores, ri.valor_produtos, ri.frete,
       ri.frete / NULLIF(ri.valor_produtos + ri.frete, 0)       AS peso_frete,
       date(o.order_purchase_timestamp)                         AS data_compra,
       strftime('%Y-%m', o.order_purchase_timestamp)            AS mes_compra,
       date(o.order_estimated_delivery_date)                    AS data_prometida,
       date(o.order_delivered_customer_date)                    AS data_entrega,
       CAST(julianday(date(o.order_delivered_customer_date)) - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) AS atraso_dias,
       CAST(julianday(date(o.order_estimated_delivery_date)) - julianday(date(o.order_purchase_timestamp)) AS INTEGER)    AS prazo_prometido_dias,
       a.review_score                                           AS nota
FROM orders o
JOIN customers c USING (customer_id)
JOIN resumo_itens ri USING (order_id)
JOIN itens pi ON pi.order_id = o.order_id AND pi.rn = 1
LEFT JOIN sellers s ON s.seller_id = pi.seller_id
LEFT JOIN avaliacao a ON a.order_id = o.order_id AND a.rn = 1
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-09-01';   -- meses das pontas incompletos ficam fora

CREATE INDEX ix_base_pedido_cliente ON base_pedido (customer_unique_id, data_compra);
CREATE UNIQUE INDEX ix_base_pedido ON base_pedido (order_id);
