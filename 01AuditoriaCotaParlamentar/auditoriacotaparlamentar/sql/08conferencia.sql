-- 08 Conferência manual da amostra de 20 casos: carrega saida/conferenciamanual20.csv e calcula a taxa de falso positivo.
--    Coluna "indício confirmado": S = o caso se sustenta; N = falso positivo. Linhas em branco não entram na taxa.
DROP TABLE IF EXISTS c;
CREATE TEMP TABLE c (posicao int, id_linha bigint, regra_amostra text, regras text, categoria text, data_emissao date,
                     vlr_liquido numeric, url_documento text, indicio_confirmado text, observacao text);
\copy c FROM 'saida/conferenciamanual20.csv' WITH (FORMAT csv, HEADER true)
DROP TABLE IF EXISTS public.conferencia_manual;
CREATE TABLE public.conferencia_manual AS
SELECT posicao, id_linha, regra_amostra, regras, upper(trim(indicio_confirmado)) = 'S' AS indicio_confirmado, observacao
FROM c WHERE trim(COALESCE(indicio_confirmado, '')) <> '';

SELECT COALESCE(regra_amostra, 'TOTAL') AS regra,
       COUNT(*) AS conferidos,
       COUNT(*) FILTER (WHERE NOT indicio_confirmado) AS falsos_positivos,
       round(100.0 * COUNT(*) FILTER (WHERE NOT indicio_confirmado) / COUNT(*), 1) AS taxa_falso_positivo_pct
FROM public.conferencia_manual
GROUP BY ROLLUP (regra_amostra) ORDER BY regra_amostra NULLS LAST;

\copy (SELECT COALESCE(regra_amostra, 'TOTAL') AS regra, COUNT(*) AS conferidos, COUNT(*) FILTER (WHERE NOT indicio_confirmado) AS "falsos positivos", round(100.0 * COUNT(*) FILTER (WHERE NOT indicio_confirmado) / COUNT(*), 1) AS "taxa de falso positivo (%)" FROM public.conferencia_manual GROUP BY ROLLUP (regra_amostra) ORDER BY regra_amostra NULLS LAST) TO 'saida/falsopositivo.csv' WITH (FORMAT csv, HEADER true)
