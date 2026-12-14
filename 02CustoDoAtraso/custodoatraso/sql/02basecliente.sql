-- 02 Base do cliente: ordem de cada pedido do cliente (ROW_NUMBER), próximo pedido (LEAD) e recompra.
--    Usa todos os pedidos não cancelados para medir recompra; o atraso vem do primeiro pedido entregue.
DROP TABLE IF EXISTS base_cliente;
CREATE TABLE base_cliente AS
WITH todos AS (
  SELECT c.customer_unique_id, o.order_id, date(o.order_purchase_timestamp) AS data_compra
  FROM orders o JOIN customers c USING (customer_id)
  WHERE o.order_status NOT IN ('canceled', 'unavailable')
), seq AS (
  SELECT *,
         ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY data_compra, order_id) AS ordem,
         LEAD(data_compra) OVER (PARTITION BY customer_unique_id ORDER BY data_compra, order_id) AS proxima_compra,
         COUNT(*) OVER (PARTITION BY customer_unique_id) AS pedidos
  FROM todos
)
SELECT s.customer_unique_id,
       s.order_id                  AS primeiro_pedido,
       s.data_compra               AS primeira_compra,
       strftime('%Y-%m', s.data_compra) AS coorte,
       s.pedidos,
       s.proxima_compra,
       CAST(julianday(s.proxima_compra) - julianday(s.data_compra) AS INTEGER) AS dias_ate_recompra,
       CASE WHEN s.proxima_compra IS NOT NULL AND julianday(s.proxima_compra) - julianday(s.data_compra) BETWEEN 1 AND 180 THEN 1 ELSE 0 END AS recompra_180d,
       b.atraso_dias, b.nota, b.uf_cliente, b.categoria, b.valor_produtos + b.frete AS valor_primeiro
FROM seq s
JOIN base_pedido b ON b.order_id = s.order_id
WHERE s.ordem = 1;
