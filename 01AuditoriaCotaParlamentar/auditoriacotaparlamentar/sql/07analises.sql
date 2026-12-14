-- 07 Análises e técnicas. Rodar: psql -f sql/07analises.sql

-- A1 Quanto do gasto cai em alguma regra, por categoria
WITH marcado AS (SELECT DISTINCT id_linha FROM fila.ocorrencia)
SELECT b.categoria,
       SUM(b.vlr_liquido) AS gasto,
       SUM(b.vlr_liquido) FILTER (WHERE m.id_linha IS NOT NULL) AS gasto_com_indicio,
       round(100.0 * SUM(b.vlr_liquido) FILTER (WHERE m.id_linha IS NOT NULL) / SUM(b.vlr_liquido), 1) AS pct
FROM regras.base b LEFT JOIN marcado m USING (id_linha)
GROUP BY b.categoria
ORDER BY gasto_com_indicio DESC NULLS LAST;

-- A2 ROW_NUMBER x RANK x DENSE_RANK: categorias pelo número de regras distintas que disparam
WITH c AS (
  SELECT b.categoria, COUNT(DISTINCT o.regra) AS regras_distintas
  FROM fila.ocorrencia o JOIN regras.base b USING (id_linha) GROUP BY 1
)
SELECT categoria, regras_distintas,
       ROW_NUMBER() OVER (ORDER BY regras_distintas DESC) AS row_number,
       RANK()       OVER (ORDER BY regras_distintas DESC) AS rank,
       DENSE_RANK() OVER (ORDER BY regras_distintas DESC) AS dense_rank
FROM c ORDER BY regras_distintas DESC;

-- A3 LAG e soma acumulada: gasto mensal, variação contra o mês anterior e acumulado no ano
WITH m AS (
  SELECT ano, mes, SUM(vlr_liquido) AS gasto FROM modelo.fato_despesa GROUP BY 1,2
)
SELECT ano, mes, gasto,
       LAG(gasto) OVER (ORDER BY ano, mes) AS mes_anterior,
       round(100 * (gasto / NULLIF(LAG(gasto) OVER (ORDER BY ano, mes),0) - 1), 1) AS var_pct,
       SUM(gasto) OVER (PARTITION BY ano ORDER BY mes ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS acumulado_ano
FROM m ORDER BY ano, mes;

-- A4 Fila: quantas posições cobrem 50% e 80% do valor em risco
WITH t AS (SELECT SUM(vlr_em_risco) AS total FROM fila.revisao)
SELECT MIN(posicao) FILTER (WHERE vlr_em_risco_acumulado >= 0.5 * total) AS posicoes_50pct,
       MIN(posicao) FILTER (WHERE vlr_em_risco_acumulado >= 0.8 * total) AS posicoes_80pct,
       COUNT(*) AS fila_total
FROM fila.revisao, t;

-- A5 Benford por categoria (diagnóstico, com ressalva de amostra)
SELECT c.categoria, MAX(k.n_categoria) AS n, round(MAX(k.mad), 4) AS mad,
       CASE WHEN MAX(k.n_categoria) < 1000 THEN 'amostra pequena'
            WHEN MAX(k.mad) > 0.015 THEN 'não conforme'
            WHEN MAX(k.mad) > 0.012 THEN 'conformidade marginal'
            ELSE 'conforme' END AS leitura
FROM regras.benford_categoria k JOIN modelo.dim_categoria c USING (cod_categoria)
GROUP BY c.categoria ORDER BY n DESC;

-- A6 NULL em JOIN e COUNT: despesas sem fornecedor identificado
SELECT COUNT(*) AS linhas, COUNT(sk_fornecedor) AS com_fornecedor, COUNT(*) - COUNT(sk_fornecedor) AS sem_fornecedor
FROM modelo.fato_despesa;

-- A7 EXPLAIN antes e depois do índice
DROP INDEX IF EXISTS modelo.ix_fato_fornecedor_data;
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT data_emissao, vlr_liquido FROM modelo.fato_despesa
WHERE sk_fornecedor = (SELECT sk_fornecedor FROM modelo.dim_fornecedor ORDER BY sk_fornecedor LIMIT 1 OFFSET 100)
ORDER BY data_emissao;

CREATE INDEX ix_fato_fornecedor_data ON modelo.fato_despesa (sk_fornecedor, data_emissao);
ANALYZE modelo.fato_despesa;

EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
SELECT data_emissao, vlr_liquido FROM modelo.fato_despesa
WHERE sk_fornecedor = (SELECT sk_fornecedor FROM modelo.dim_fornecedor ORDER BY sk_fornecedor LIMIT 1 OFFSET 100)
ORDER BY data_emissao;
