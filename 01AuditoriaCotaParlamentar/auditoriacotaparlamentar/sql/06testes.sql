-- 06 Testes. Cada linha deve sair com status = 'OK'.
DROP SCHEMA IF EXISTS teste CASCADE;
CREATE SCHEMA teste;

-- Totais do arquivo oficial (preenchidos pelo carregar.sh lendo o CSV com outra ferramenta)
CREATE TABLE IF NOT EXISTS public.total_oficial (ano int PRIMARY KEY, linhas bigint, vlr_liquido numeric(16,2));

CREATE VIEW teste.resultado AS
WITH banco AS (
  SELECT ano_arquivo AS ano, COUNT(*) AS linhas, SUM(vlr_liquido) AS vlr_liquido FROM tratado.despesa GROUP BY 1
), fato AS (
  SELECT t.ano_arquivo AS ano, SUM(f.vlr_liquido) AS vlr_liquido
  FROM modelo.fato_despesa f JOIN tratado.despesa t USING (id_linha) GROUP BY 1
)
SELECT 'T01 total líquido do banco = arquivo oficial, ' || o.ano AS teste,
       o.vlr_liquido AS esperado, b.vlr_liquido AS obtido,
       CASE WHEN o.vlr_liquido = b.vlr_liquido THEN 'OK' ELSE 'FALHA' END AS status
FROM public.total_oficial o LEFT JOIN banco b USING (ano)
UNION ALL
SELECT 'T02 linhas do banco = arquivo oficial, ' || o.ano, o.linhas, b.linhas,
       CASE WHEN o.linhas = b.linhas THEN 'OK' ELSE 'FALHA' END
FROM public.total_oficial o LEFT JOIN banco b USING (ano)
UNION ALL
SELECT 'T03 fato preserva o total, ' || b.ano, b.vlr_liquido, f.vlr_liquido,
       CASE WHEN b.vlr_liquido = f.vlr_liquido THEN 'OK' ELSE 'FALHA' END
FROM banco b JOIN fato f USING (ano)
UNION ALL
SELECT 'T04 documento = glosa + líquido (sem restituição)', 0,
       COUNT(*) FILTER (WHERE vlr_documento - vlr_glosa <> vlr_liquido AND vlr_restituicao = 0),
       CASE WHEN COUNT(*) FILTER (WHERE vlr_documento - vlr_glosa <> vlr_liquido AND vlr_restituicao = 0) = 0 THEN 'OK' ELSE 'AVISO' END
FROM tratado.despesa
UNION ALL
SELECT 'T05 fato sem parlamentar', 0, COUNT(*) FILTER (WHERE sk_parlamentar IS NULL),
       CASE WHEN COUNT(*) FILTER (WHERE sk_parlamentar IS NULL) = 0 THEN 'OK' ELSE 'FALHA' END
FROM modelo.fato_despesa
UNION ALL
SELECT 'T06 id anônimo único', COUNT(*), COUNT(DISTINCT id_anonimo),
       CASE WHEN COUNT(*) = COUNT(DISTINCT id_anonimo) THEN 'OK' ELSE 'FALHA' END
FROM modelo.dim_parlamentar
UNION ALL
SELECT 'T07 fila sem nome ou partido', 0, COUNT(*),
       CASE WHEN COUNT(*) = 0 THEN 'OK' ELSE 'FALHA' END
FROM information_schema.columns
WHERE table_schema IN ('fila','regras','modelo') AND column_name ~ '(nome_parlamentar|partido)'
UNION ALL
SELECT 'T08 fila ordenada e sem lacunas', COUNT(*), MAX(posicao),
       CASE WHEN COUNT(*) = MAX(posicao) THEN 'OK' ELSE 'FALHA' END
FROM fila.revisao;
