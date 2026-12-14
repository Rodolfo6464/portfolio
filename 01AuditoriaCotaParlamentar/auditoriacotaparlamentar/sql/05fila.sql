-- 05 Nota de risco e fila de revisão. Ordem: risco ponderado = nota (soma dos pesos das regras) x valor em risco.
DROP SCHEMA IF EXISTS fila CASCADE;
CREATE SCHEMA fila;

CREATE TABLE fila.ocorrencia AS SELECT * FROM regras.ocorrencias;
CREATE INDEX ON fila.ocorrencia (id_linha);

CREATE TABLE fila.revisao AS
WITH n AS (
  SELECT o.id_linha,
         SUM(p.peso) AS nota,
         string_agg(o.regra, ',' ORDER BY o.regra) AS regras,
         COUNT(*) AS qtd_regras,
         MAX(o.vlr_em_risco) AS vlr_em_risco
  FROM fila.ocorrencia o JOIN regras.peso p USING (regra)
  GROUP BY o.id_linha
)
SELECT ROW_NUMBER() OVER (ORDER BY n.nota * n.vlr_em_risco DESC, n.id_linha) AS posicao,
       n.id_linha, dp.id_anonimo, f.ano, c.categoria, df.fornecedor_doc, f.data_emissao,
       f.vlr_liquido, n.vlr_em_risco, n.nota, n.qtd_regras, n.regras,
       round(n.nota * n.vlr_em_risco, 2) AS risco_ponderado,
       SUM(n.vlr_em_risco) OVER (ORDER BY n.nota * n.vlr_em_risco DESC, n.id_linha) AS vlr_em_risco_acumulado,
       f.url_documento
FROM n
JOIN modelo.fato_despesa f USING (id_linha)
JOIN modelo.dim_parlamentar dp USING (sk_parlamentar)
JOIN modelo.dim_categoria c USING (cod_categoria)
LEFT JOIN modelo.dim_fornecedor df USING (sk_fornecedor);
ALTER TABLE fila.revisao ADD PRIMARY KEY (id_linha);
COMMENT ON TABLE fila.revisao IS 'Fila de revisão anônima. Indício para revisão, não irregularidade.';

-- Resumo por regra (gráfico da vitrine)
CREATE VIEW fila.resumo_regra AS
SELECT o.regra, p.descricao, COUNT(*) AS despesas, SUM(o.vlr_em_risco) AS vlr_em_risco,
       round(100 * SUM(o.vlr_em_risco) / (SELECT SUM(vlr_liquido) FROM regras.base), 2) AS pct_do_gasto
FROM fila.ocorrencia o JOIN regras.peso p USING (regra)
GROUP BY o.regra, p.descricao ORDER BY o.regra;

-- Amostra de 20 casos para conferência manual: 2 por regra (posição mais alta em que a regra aparece) + topo da fila
CREATE TABLE fila.amostra_conferencia AS
WITH por_regra AS (
  SELECT r.posicao, r.id_linha, o.regra AS regra_amostra,
         ROW_NUMBER() OVER (PARTITION BY o.regra ORDER BY r.posicao) AS rn
  FROM fila.revisao r JOIN fila.ocorrencia o USING (id_linha)
), unico AS (
  SELECT DISTINCT ON (id_linha) * FROM por_regra WHERE rn <= 5 ORDER BY id_linha, rn, regra_amostra
), por_regra2 AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY regra_amostra ORDER BY posicao) AS rn2 FROM unico
), sel AS (
  SELECT id_linha, regra_amostra, 1 AS prioridade, posicao FROM por_regra2 WHERE rn2 <= 2
  UNION ALL
  SELECT id_linha, 'TOPO', 2, posicao FROM fila.revisao WHERE posicao <= 40
), final AS (
  SELECT DISTINCT ON (id_linha) * FROM sel ORDER BY id_linha, prioridade
)
SELECT r.posicao, r.id_linha, f.regra_amostra, r.regras, r.categoria, r.fornecedor_doc, r.data_emissao,
       r.vlr_liquido, r.url_documento
FROM (SELECT * FROM final ORDER BY prioridade, posicao LIMIT 20) f
JOIN fila.revisao r USING (id_linha)
ORDER BY r.posicao;
