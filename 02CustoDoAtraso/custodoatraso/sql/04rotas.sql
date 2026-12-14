-- 04 Onde agir: rotas (UF vendedor > UF cliente) e vendedores que concentram atrasos, com participação acumulada.
DROP VIEW IF EXISTS rotas;
CREATE VIEW rotas AS
SELECT rota, uf_vendedor, uf_cliente, COUNT(*) AS pedidos,
       SUM(atraso_dias > 0) AS atrasados,
       1.0 * SUM(atraso_dias > 0) / COUNT(*) AS taxa_atraso,
       AVG(CASE WHEN atraso_dias > 0 THEN atraso_dias END) AS atraso_medio_dias,
       1.0 * SUM(atraso_dias > 0) / SUM(SUM(atraso_dias > 0)) OVER () AS pct_dos_atrasos,
       SUM(SUM(atraso_dias > 0)) OVER (ORDER BY SUM(atraso_dias > 0) DESC, rota ROWS UNBOUNDED PRECEDING)
         * 1.0 / SUM(SUM(atraso_dias > 0)) OVER () AS pct_acumulado,
       RANK() OVER (ORDER BY SUM(atraso_dias > 0) DESC) AS posicao
FROM base_pedido
WHERE uf_vendedor IS NOT NULL
GROUP BY rota, uf_vendedor, uf_cliente;

DROP VIEW IF EXISTS vendedores;
CREATE VIEW vendedores AS
SELECT seller_id, uf_vendedor, COUNT(*) AS pedidos, SUM(atraso_dias > 0) AS atrasados,
       1.0 * SUM(atraso_dias > 0) / COUNT(*) AS taxa_atraso,
       SUM(SUM(atraso_dias > 0)) OVER (ORDER BY SUM(atraso_dias > 0) DESC, seller_id ROWS UNBOUNDED PRECEDING)
         * 1.0 / SUM(SUM(atraso_dias > 0)) OVER () AS pct_acumulado,
       ROW_NUMBER() OVER (ORDER BY SUM(atraso_dias > 0) DESC, seller_id) AS posicao
FROM base_pedido
GROUP BY seller_id, uf_vendedor;
