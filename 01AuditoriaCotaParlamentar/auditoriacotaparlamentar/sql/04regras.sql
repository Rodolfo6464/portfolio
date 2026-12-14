-- 04 Regras de auditoria. Cada view devolve: id_linha, regra, detalhe, vlr_em_risco.
-- Resultado = indício para revisão, não irregularidade.
DROP SCHEMA IF EXISTS regras CASCADE;
CREATE SCHEMA regras;

-- Base comum: sem compensações e sem valores zerados
CREATE VIEW regras.base AS
SELECT f.*, c.categoria, c.uso_em_fim_de_semana_esperado, d.fornecedor_doc, d.tipo AS tipo_fornecedor, d.doc_valido,
       t.fim_de_semana
FROM modelo.fato_despesa f
JOIN modelo.dim_categoria c USING (cod_categoria)
LEFT JOIN modelo.dim_fornecedor d USING (sk_fornecedor)
LEFT JOIN modelo.dim_tempo t ON t.data = f.data_emissao
WHERE NOT f.eh_compensacao AND f.vlr_liquido > 0;
COMMENT ON VIEW regras.base IS 'Despesas positivas, sem compensações de bilhete.';

-- R01 Mesmo documento reembolsado mais de uma vez (mesmo parlamentar, fornecedor, número, data e valor)
--     Exige pedidos de reembolso distintos (ide_documento) e soma reembolsada acima do valor do documento:
--     um documento pago em parcelas mensais (soma = valor do documento) não é duplicidade.
--     Correção feita após a conferência da amostra (caso de documento dividido em 2 meses).
CREATE VIEW regras.r01_documento_duplicado (id_linha, regra, detalhe, vlr_em_risco) AS
WITH x AS (
  SELECT b.id_linha, b.vlr_liquido, b.vlr_documento, t.ide_documento,
         DENSE_RANK() OVER (PARTITION BY b.sk_parlamentar, b.sk_fornecedor, b.numero_documento, b.data_emissao, b.vlr_documento
                            ORDER BY t.ide_documento) AS ocorrencia,
         SUM(b.vlr_liquido) OVER (PARTITION BY b.sk_parlamentar, b.sk_fornecedor, b.numero_documento, b.data_emissao, b.vlr_documento) AS soma_reembolsada
  FROM regras.base b JOIN tratado.despesa t USING (id_linha)
  WHERE b.numero_documento IS NOT NULL AND b.numero_documento !~ '^0+$' AND COALESCE(b.parcela,0) = 0
)
SELECT id_linha, 'R01', 'pedido ' || ocorrencia || ' do mesmo documento; reembolsado R$ ' || round(soma_reembolsada) || ' de R$ ' || round(vlr_documento),
       vlr_liquido
FROM x
WHERE ocorrencia > 1 AND soma_reembolsada > vlr_documento + 0.01;

-- R02 Mesmo fornecedor, número, data e valor em parlamentares diferentes
CREATE VIEW regras.r02_documento_compartilhado (id_linha, regra, detalhe, vlr_em_risco) AS
WITH g AS (
  SELECT sk_fornecedor, numero_documento, data_emissao, vlr_documento, COUNT(DISTINCT sk_parlamentar) AS parlamentares
  FROM regras.base
  WHERE numero_documento IS NOT NULL AND numero_documento !~ '^(0+|S/?N)$' AND categoria !~ 'PASSAGEM'
  GROUP BY 1,2,3,4
  HAVING COUNT(DISTINCT sk_parlamentar) > 1
)
SELECT b.id_linha, 'R02', g.parlamentares || ' parlamentares', b.vlr_liquido
FROM regras.base b
JOIN g USING (sk_fornecedor, numero_documento, data_emissao, vlr_documento);

-- R03 Valor muito acima do normal da categoria: z robusto (mediana e MAD) > 5 e acima do percentil 99
CREATE VIEW regras.r03_valor_atipico (id_linha, regra, detalhe, vlr_em_risco) AS
WITH med AS (
  SELECT cod_categoria, percentile_cont(0.5) WITHIN GROUP (ORDER BY vlr_liquido) AS mediana
  FROM regras.base GROUP BY 1
), mad AS (
  SELECT b.cod_categoria, m.mediana,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY abs(b.vlr_liquido - m.mediana)) AS mad
  FROM regras.base b JOIN med m USING (cod_categoria) GROUP BY 1,2
), z AS (
  SELECT b.id_linha, b.vlr_liquido, m.mediana,
         0.6745 * (b.vlr_liquido - m.mediana) / NULLIF(m.mad,0) AS z_robusto,
         PERCENT_RANK() OVER (PARTITION BY b.cod_categoria ORDER BY b.vlr_liquido) AS pct
  FROM regras.base b JOIN mad m USING (cod_categoria)
)
SELECT id_linha, 'R03', 'z robusto ' || round(z_robusto::numeric,1) || ' | mediana ' || round(mediana::numeric,2),
       round((vlr_liquido - mediana)::numeric,2)
FROM z WHERE z_robusto > 5 AND pct >= 0.99;

-- R04 Concentração: um fornecedor com mais de 80% do gasto anual do parlamentar na categoria (mín. R$ 30 mil)
--     Aluguel de escritório fica de fora: concentração ali é esperada.
CREATE VIEW regras.r04_concentracao_fornecedor (id_linha, regra, detalhe, vlr_em_risco) AS
WITH s AS (
  SELECT sk_parlamentar, ano, cod_categoria, sk_fornecedor, SUM(vlr_liquido) AS v
  FROM regras.base
  WHERE categoria ~ '(DIVULGAÇÃO|LOCAÇÃO OU FRETAMENTO DE VEÍCULOS|CONSULTORIA|SEGURANÇA)'
  GROUP BY 1,2,3,4
), r AS (
  SELECT *, SUM(v) OVER (PARTITION BY sk_parlamentar, ano, cod_categoria) AS total,
         RANK() OVER (PARTITION BY sk_parlamentar, ano, cod_categoria ORDER BY v DESC) AS posicao
  FROM s
)
SELECT b.id_linha, 'R04', round(100 * r.v / r.total, 1) || '% da categoria no ano', b.vlr_liquido
FROM r JOIN regras.base b USING (sk_parlamentar, ano, cod_categoria, sk_fornecedor)
WHERE r.posicao = 1 AND r.total >= 30000 AND r.v / r.total > 0.8;

-- R05 Fornecedor (PJ) de divulgação, consultoria, veículos ou segurança que atende um único parlamentar, acima de R$ 100 mil
CREATE VIEW regras.r05_fornecedor_exclusivo (id_linha, regra, detalhe, vlr_em_risco) AS
WITH alvo AS (
  SELECT * FROM regras.base
  WHERE tipo_fornecedor = 'PJ' AND categoria ~ '(DIVULGAÇÃO|LOCAÇÃO OU FRETAMENTO DE VEÍCULOS|CONSULTORIA|SEGURANÇA)'
), f AS (
  SELECT sk_fornecedor, COUNT(DISTINCT sk_parlamentar) AS parlamentares, SUM(vlr_liquido) AS v FROM alvo GROUP BY 1
)
SELECT a.id_linha, 'R05', 'R$ ' || round(f.v) || ' com um único parlamentar', a.vlr_liquido
FROM f JOIN alvo a USING (sk_fornecedor)
WHERE f.parlamentares = 1 AND f.v > 100000;

-- R06 Emissão em sábado ou domingo em categorias de expediente (escritório, divulgação, assinaturas, postais)
CREATE VIEW regras.r06_dia_atipico (id_linha, regra, detalhe, vlr_em_risco) AS
SELECT id_linha, 'R06', to_char(data_emissao,'TMDay DD/MM/YYYY'), vlr_liquido
FROM regras.base
WHERE fim_de_semana AND NOT uso_em_fim_de_semana_esperado
  AND categoria ~ '(MANUTENÇÃO DE ESCRITÓRIO|DIVULGAÇÃO|ASSINATURA|POSTAIS|CONSULTORIA)';

-- R07 Lei de Benford por categoria (diagnóstico) e por fornecedor (regra).
--     Categorias com preço tabelado (combustível, passagens, telefonia) não seguem Benford por natureza: ficam de fora.
--     Fornecedor só entra com 100+ documentos; MAD > 0,03 indica forte desvio. Amostra pequena = sem conclusão.
CREATE VIEW regras.benford_categoria AS
WITH d AS (
  SELECT cod_categoria, left(regexp_replace(vlr_documento::text,'[^1-9]','','g'),1)::int AS digito
  FROM regras.base WHERE vlr_documento >= 10
), p AS (
  SELECT cod_categoria, digito, COUNT(*) AS n,
         COUNT(*)::numeric / SUM(COUNT(*)) OVER (PARTITION BY cod_categoria) AS observado,
         log(1 + 1.0 / digito) AS esperado,
         SUM(COUNT(*)) OVER (PARTITION BY cod_categoria) AS n_categoria
  FROM d GROUP BY 1,2
)
SELECT p.*, AVG(abs(observado - esperado)) OVER (PARTITION BY cod_categoria) AS mad,
       CASE WHEN n_categoria < 1000 THEN 'amostra pequena' ELSE NULL END AS ressalva
FROM p;

CREATE VIEW regras.benford_fornecedor AS
WITH d AS (
  SELECT sk_fornecedor, vlr_documento, left(regexp_replace(vlr_documento::text,'[^1-9]','','g'),1)::int AS digito
  FROM regras.base
  WHERE vlr_documento >= 10 AND categoria !~ '(COMBUST|PASSAGEM|TELEFONIA|AUXÍLIO-MORADIA|TÁXI)'
), elegivel AS (   -- Benford só se aplica a valores livres que variam em várias ordens de grandeza
  SELECT sk_fornecedor FROM d GROUP BY 1
  HAVING COUNT(DISTINCT vlr_documento) >= 50 AND log(MAX(vlr_documento) / MIN(vlr_documento)) >= 2
), p AS (
  SELECT sk_fornecedor, digito, COUNT(*)::numeric / SUM(COUNT(*)) OVER (PARTITION BY sk_fornecedor) AS observado,
         log(1 + 1.0 / digito) AS esperado, SUM(COUNT(*)) OVER (PARTITION BY sk_fornecedor) AS n
  FROM d JOIN elegivel USING (sk_fornecedor) GROUP BY 1,2
)
SELECT sk_fornecedor, MAX(n) AS n, AVG(abs(observado - esperado)) AS mad
FROM p GROUP BY 1;

CREATE VIEW regras.r07_benford (id_linha, regra, detalhe, vlr_em_risco) AS
SELECT b.id_linha, 'R07', 'fornecedor com MAD ' || round(k.mad,3) || ' em ' || k.n || ' documentos', b.vlr_liquido
FROM regras.benford_fornecedor k
JOIN regras.base b USING (sk_fornecedor)
WHERE k.n >= 100 AND k.mad > 0.03 AND b.categoria !~ '(COMBUST|PASSAGEM|TELEFONIA|AUXÍLIO-MORADIA|TÁXI)';

-- R08 Fracionamento: 3 ou mais documentos distintos do mesmo fornecedor para o mesmo parlamentar no mesmo dia
CREATE VIEW regras.r08_fracionamento (id_linha, regra, detalhe, vlr_em_risco) AS
WITH alvo AS (
  SELECT * FROM regras.base
  WHERE categoria !~ '(COMBUST|ALIMENTA|TÁXI|PASSAGEM|HOSPEDAGEM)' AND data_emissao IS NOT NULL
), g AS (
  SELECT sk_parlamentar, sk_fornecedor, data_emissao,
         COUNT(DISTINCT numero_documento) AS docs_no_dia, SUM(vlr_liquido) AS total_dia
  FROM alvo GROUP BY 1,2,3
  HAVING COUNT(DISTINCT numero_documento) >= 3
)
SELECT a.id_linha, 'R08', g.docs_no_dia || ' documentos no dia, total R$ ' || round(g.total_dia), a.vlr_liquido
FROM alvo a JOIN g USING (sk_parlamentar, sk_fornecedor, data_emissao);

-- R09 CNPJ/CPF do fornecedor com dígito verificador inválido (exceto passagens, exterior e códigos internos da Câmara)
CREATE VIEW regras.r09_documento_invalido (id_linha, regra, detalhe, vlr_em_risco) AS
SELECT id_linha, 'R09', 'documento ' || COALESCE(tipo_fornecedor,'ausente') || ' inválido', vlr_liquido
FROM regras.base
WHERE NOT COALESCE(doc_valido,false) AND categoria !~ 'PASSAGEM' AND COALESCE(tipo_documento,0) <> 2
  AND COALESCE(fornecedor_doc,'') !~ '^0{10,}\d{1,4}$';   -- códigos internos da Câmara (ex.: telefonia funcional)

-- Todas as ocorrências
CREATE VIEW regras.ocorrencias AS
SELECT * FROM regras.r01_documento_duplicado UNION ALL
SELECT * FROM regras.r02_documento_compartilhado UNION ALL
SELECT * FROM regras.r03_valor_atipico UNION ALL
SELECT * FROM regras.r04_concentracao_fornecedor UNION ALL
SELECT * FROM regras.r05_fornecedor_exclusivo UNION ALL
SELECT * FROM regras.r06_dia_atipico UNION ALL
SELECT * FROM regras.r07_benford UNION ALL
SELECT * FROM regras.r08_fracionamento UNION ALL
SELECT * FROM regras.r09_documento_invalido;

CREATE TABLE regras.peso (regra text PRIMARY KEY, peso numeric, descricao text);
INSERT INTO regras.peso VALUES
 ('R01', 3.0, 'Documento reembolsado mais de uma vez'),
 ('R02', 2.0, 'Mesmo documento em parlamentares diferentes'),
 ('R03', 2.0, 'Valor muito acima do normal da categoria'),
 ('R04', 1.0, 'Concentração em um fornecedor'),
 ('R05', 1.0, 'Fornecedor de um único parlamentar'),
 ('R06', 1.0, 'Emissão em fim de semana'),
 ('R07', 0.5, 'Fornecedor fora da Lei de Benford'),
 ('R08', 1.5, 'Vários documentos no mesmo dia'),
 ('R09', 2.0, 'CNPJ/CPF inválido');
