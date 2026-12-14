-- 03 Coortes: clientes por mês da primeira compra e % que voltou a comprar em cada mês seguinte.
DROP TABLE IF EXISTS coorte;
CREATE TABLE coorte AS
WITH compras AS (
  SELECT DISTINCT c.customer_unique_id, strftime('%Y-%m', o.order_purchase_timestamp) AS mes
  FROM orders o JOIN customers c USING (customer_id)
  WHERE o.order_status NOT IN ('canceled', 'unavailable')
), primeira AS (
  SELECT customer_unique_id, MIN(mes) AS coorte FROM compras GROUP BY 1
), meses AS (
  SELECT p.coorte, c.customer_unique_id,
         (CAST(substr(c.mes,1,4) AS INT) - CAST(substr(p.coorte,1,4) AS INT)) * 12
         + CAST(substr(c.mes,6,2) AS INT) - CAST(substr(p.coorte,6,2) AS INT) AS mes_relativo
  FROM compras c JOIN primeira p USING (customer_unique_id)
)
SELECT coorte, mes_relativo, COUNT(DISTINCT customer_unique_id) AS clientes,
       1.0 * COUNT(DISTINCT customer_unique_id) / FIRST_VALUE(COUNT(DISTINCT customer_unique_id)) OVER (PARTITION BY coorte ORDER BY mes_relativo) AS taxa
FROM meses
WHERE coorte BETWEEN '2017-01' AND '2018-08'
GROUP BY coorte, mes_relativo;
