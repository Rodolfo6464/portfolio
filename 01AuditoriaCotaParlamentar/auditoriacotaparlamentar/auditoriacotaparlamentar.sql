-- Auditoria da Cota Parlamentar 2023-2025 | PostgreSQL 16
-- Arquivo consolidado para leitura. Para rodar do zero use carregar.ps1 ou carregar.sh (ver README).

-- Carrega um arquivo anual (COPY no servidor; usado pelo carregar.ps1 com Docker). Uso: psql -v arq=/dados/Ano-2025.csv -v ano=2025 -f /sql/00cargaarquivo.sql
COPY bruto.despesa("txNomeParlamentar","cpf","ideCadastro","nuCarteiraParlamentar","nuLegislatura","sgUF","sgPartido","codLegislatura","numSubCota","txtDescricao","numEspecificacaoSubCota","txtDescricaoEspecificacao","txtFornecedor","txtCNPJCPF","txtNumero","indTipoDocumento","datEmissao","vlrDocumento","vlrGlosa","vlrLiquido","numMes","numAno","numParcela","txtPassageiro","txtTrecho","numLote","numRessarcimento","datPagamentoRestituicao","vlrRestituicao","nuDeputadoId","ideDocumento","urlDocumento") FROM :'arq' WITH (FORMAT csv, HEADER true, DELIMITER ';', QUOTE '"', ENCODING 'UTF8');
UPDATE bruto.despesa SET arquivo = :ano WHERE arquivo IS NULL;
-- 01 Camada bruta: arquivo oficial carregado sem alteração (tudo texto)
DROP SCHEMA IF EXISTS bruto CASCADE;
CREATE SCHEMA bruto;
CREATE TABLE bruto.despesa (
  "txNomeParlamentar" text, "cpf" text, "ideCadastro" text, "nuCarteiraParlamentar" text, "nuLegislatura" text,
  "sgUF" text, "sgPartido" text, "codLegislatura" text, "numSubCota" text, "txtDescricao" text,
  "numEspecificacaoSubCota" text, "txtDescricaoEspecificacao" text, "txtFornecedor" text, "txtCNPJCPF" text,
  "txtNumero" text, "indTipoDocumento" text, "datEmissao" text, "vlrDocumento" text, "vlrGlosa" text,
  "vlrLiquido" text, "numMes" text, "numAno" text, "numParcela" text, "txtPassageiro" text, "txtTrecho" text,
  "numLote" text, "numRessarcimento" text, "datPagamentoRestituicao" text, "vlrRestituicao" text,
  "nuDeputadoId" text, "ideDocumento" text, "urlDocumento" text,
  arquivo int,
  id_linha bigserial PRIMARY KEY
);
-- 02 Camada tratada: tipos corretos, documento só com dígitos, marcações de liderança e compensação
DROP SCHEMA IF EXISTS tratado CASCADE;
CREATE SCHEMA tratado;

CREATE TABLE tratado.despesa AS
SELECT
  b.id_linha,
  b.arquivo                                                   AS ano_arquivo,
  NULLIF(b."numAno",'')::int                                  AS ano,
  NULLIF(b."numMes",'')::int                                  AS mes,
  NULLIF(left(b."datEmissao",10),'')::date                    AS data_emissao,
  NULLIF(b."nuDeputadoId",'')::int                            AS deputado_id,
  b."txNomeParlamentar"                                       AS nome_parlamentar,
  NULLIF(b."sgUF",'NA')                                       AS uf,
  NULLIF(b."sgPartido",'')                                    AS partido,
  NULLIF(b."numSubCota",'')::int                              AS cod_categoria,
  trim(trailing '.' from trim(b."txtDescricao"))              AS categoria,
  NULLIF(b."txtDescricaoEspecificacao",'')                    AS especificacao,
  upper(trim(b."txtFornecedor"))                              AS fornecedor_nome,
  NULLIF(regexp_replace(b."txtCNPJCPF",'\D','','g'),'')       AS fornecedor_doc,
  NULLIF(trim(b."txtNumero"),'')                              AS numero_documento,
  NULLIF(b."indTipoDocumento",'')::int                        AS tipo_documento,
  COALESCE(NULLIF(b."vlrDocumento",''),'0')::numeric(14,2)    AS vlr_documento,
  COALESCE(NULLIF(b."vlrGlosa",''),'0')::numeric(14,2)        AS vlr_glosa,
  COALESCE(NULLIF(b."vlrLiquido",''),'0')::numeric(14,2)      AS vlr_liquido,
  COALESCE(NULLIF(b."vlrRestituicao",''),'0')::numeric(14,2)  AS vlr_restituicao,
  NULLIF(b."numParcela",'')::int                              AS parcela,
  NULLIF(b."txtTrecho",'')                                    AS trecho,
  NULLIF(b."ideDocumento",'')                                 AS ide_documento,
  NULLIF(b."urlDocumento",'')                                 AS url_documento,
  (NULLIF(b."cpf",'') IS NULL)                                AS eh_lideranca,
  (COALESCE(NULLIF(b."vlrLiquido",''),'0')::numeric < 0
   OR COALESCE(NULLIF(b."vlrDocumento",''),'0')::numeric < 0) AS eh_compensacao
FROM bruto.despesa b;

ALTER TABLE tratado.despesa ADD PRIMARY KEY (id_linha);
COMMENT ON COLUMN tratado.despesa.vlr_liquido IS 'Valor reembolsado = documento - glosa. Base de todas as somas.';
COMMENT ON COLUMN tratado.despesa.eh_compensacao IS 'Bilhete aéreo cancelado/compensado: valor negativo.';
COMMENT ON COLUMN tratado.despesa.eh_lideranca IS 'Linha de liderança de partido, sem deputado.';
-- 03 Modelo: fato de despesa + dimensões. Identificadores anônimos para parlamentar.
DROP SCHEMA IF EXISTS modelo CASCADE;
CREATE SCHEMA modelo;

-- Dígito verificador de CNPJ/CPF
CREATE FUNCTION modelo.doc_valido(doc text) RETURNS boolean LANGUAGE plpgsql IMMUTABLE AS $$
DECLARE
  n int[]; s int; d1 int; d2 int; i int; p1 int[] := '{5,4,3,2,9,8,7,6,5,4,3,2}'; p2 int[] := '{6,5,4,3,2,9,8,7,6,5,4,3,2}';
BEGIN
  IF doc IS NULL OR doc !~ '^\d+$' THEN RETURN false; END IF;
  IF length(doc) NOT IN (11,14) OR doc ~ '^(\d)\1+$' THEN RETURN false; END IF;
  n := regexp_split_to_array(doc,'')::int[];
  IF length(doc) = 14 THEN
    s := 0; FOR i IN 1..12 LOOP s := s + n[i]*p1[i]; END LOOP;
    d1 := CASE WHEN s % 11 < 2 THEN 0 ELSE 11 - s % 11 END;
    s := 0; FOR i IN 1..13 LOOP s := s + n[i]*p2[i]; END LOOP;
    d2 := CASE WHEN s % 11 < 2 THEN 0 ELSE 11 - s % 11 END;
    RETURN d1 = n[13] AND d2 = n[14];
  ELSE
    s := 0; FOR i IN 1..9 LOOP s := s + n[i]*(11-i); END LOOP;
    d1 := CASE WHEN s % 11 < 2 THEN 0 ELSE 11 - s % 11 END;
    s := 0; FOR i IN 1..10 LOOP s := s + n[i]*(12-i); END LOOP;
    d2 := CASE WHEN s % 11 < 2 THEN 0 ELSE 11 - s % 11 END;
    RETURN d1 = n[10] AND d2 = n[11];
  END IF;
END $$;

-- Sal aleatório, gerado uma vez e guardado só no banco local: impede reverter o id anônimo a partir do código público
CREATE TABLE IF NOT EXISTS public.config_anonimizacao (sal text NOT NULL);
INSERT INTO public.config_anonimizacao SELECT md5(random()::text || clock_timestamp()::text)
WHERE NOT EXISTS (SELECT 1 FROM public.config_anonimizacao);

CREATE TABLE modelo.dim_parlamentar AS
WITH base AS (
  SELECT DISTINCT
         CASE WHEN eh_lideranca THEN 'L:' || nome_parlamentar ELSE 'D:' || deputado_id END AS chave,
         eh_lideranca
  FROM tratado.despesa
), sal AS (SELECT sal FROM public.config_anonimizacao LIMIT 1)
SELECT row_number() OVER (ORDER BY md5(chave || sal.sal)) AS sk_parlamentar,
       chave,
       CASE WHEN eh_lideranca THEN 'LID' ELSE 'DEP' END
         || lpad(row_number() OVER (PARTITION BY eh_lideranca ORDER BY md5(chave || sal.sal))::text, 4, '0') AS id_anonimo,
       eh_lideranca
FROM base, sal;
ALTER TABLE modelo.dim_parlamentar ADD PRIMARY KEY (sk_parlamentar);
COMMENT ON TABLE modelo.dim_parlamentar IS 'Sem nome e sem partido. id_anonimo é o único identificador publicado.';

CREATE TABLE modelo.dim_fornecedor AS
WITH nomes AS (
  SELECT fornecedor_doc, fornecedor_nome,
         ROW_NUMBER() OVER (PARTITION BY fornecedor_doc ORDER BY count(*) DESC, fornecedor_nome) AS rn
  FROM tratado.despesa
  WHERE fornecedor_doc IS NOT NULL
  GROUP BY fornecedor_doc, fornecedor_nome
)
SELECT row_number() OVER (ORDER BY fornecedor_doc) AS sk_fornecedor,
       fornecedor_doc,
       fornecedor_nome,
       CASE length(fornecedor_doc) WHEN 14 THEN 'PJ' WHEN 11 THEN 'PF' ELSE 'Outro' END AS tipo,
       modelo.doc_valido(fornecedor_doc) AS doc_valido
FROM nomes WHERE rn = 1;
ALTER TABLE modelo.dim_fornecedor ADD PRIMARY KEY (sk_fornecedor);
CREATE UNIQUE INDEX ON modelo.dim_fornecedor (fornecedor_doc);

CREATE TABLE modelo.dim_categoria AS
SELECT DISTINCT ON (cod_categoria) cod_categoria, categoria,
       categoria ~* '(PASSAGE|COMBUST|ALIMENTA|HOSPEDAGEM|TÁXI|LOCAÇÃO OU FRETAMENTO|SEGURANÇA)' AS uso_em_fim_de_semana_esperado
FROM tratado.despesa
ORDER BY cod_categoria, categoria;
ALTER TABLE modelo.dim_categoria ADD PRIMARY KEY (cod_categoria);

CREATE TABLE modelo.dim_tempo AS
SELECT d::date AS data, extract(year FROM d)::int AS ano, extract(month FROM d)::int AS mes,
       extract(isodow FROM d)::int AS dia_semana, extract(isodow FROM d) IN (6,7) AS fim_de_semana
FROM generate_series('2000-01-01'::date, '2030-12-31'::date, interval '1 day') d;
ALTER TABLE modelo.dim_tempo ADD PRIMARY KEY (data);

CREATE TABLE modelo.fato_despesa AS
SELECT t.id_linha,
       p.sk_parlamentar,
       f.sk_fornecedor,
       t.cod_categoria,
       t.data_emissao,
       t.ano, t.mes,
       t.numero_documento,
       t.tipo_documento,
       t.parcela,
       t.vlr_documento, t.vlr_glosa, t.vlr_liquido,
       t.eh_compensacao,
       t.url_documento
FROM tratado.despesa t
JOIN modelo.dim_parlamentar p
  ON p.chave = CASE WHEN t.eh_lideranca THEN 'L:' || t.nome_parlamentar ELSE 'D:' || t.deputado_id END
LEFT JOIN modelo.dim_fornecedor f ON f.fornecedor_doc = t.fornecedor_doc;
ALTER TABLE modelo.fato_despesa ADD PRIMARY KEY (id_linha);
ALTER TABLE modelo.fato_despesa ADD FOREIGN KEY (sk_parlamentar) REFERENCES modelo.dim_parlamentar;
ALTER TABLE modelo.fato_despesa ADD FOREIGN KEY (sk_fornecedor) REFERENCES modelo.dim_fornecedor;
ALTER TABLE modelo.fato_despesa ADD FOREIGN KEY (cod_categoria) REFERENCES modelo.dim_categoria;
COMMENT ON TABLE modelo.fato_despesa IS 'Grão: uma linha do arquivo oficial (um documento ou parcela reembolsada).';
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
-- 09 Exporta as tabelas de resultado para saida/. Uso: psql -d cota -f sql/09exportar.sql  (na pasta do projeto)
\copy (SELECT regra, descricao AS "descrição", despesas, vlr_em_risco AS "valor em risco", pct_do_gasto AS "pct do gasto" FROM fila.resumo_regra) TO 'saida/resumoregra.csv' WITH (FORMAT csv, HEADER true)
\copy (SELECT posicao AS "posição", id_anonimo AS "id anônimo", ano, categoria, vlr_liquido AS "valor líquido", vlr_em_risco AS "valor em risco", nota, regras, risco_ponderado AS "risco ponderado" FROM fila.revisao WHERE posicao <= 100 ORDER BY posicao) TO 'saida/filatop100.csv' WITH (FORMAT csv, HEADER true)
\copy (SELECT * FROM teste.resultado) TO 'saida/testes.csv' WITH (FORMAT csv, HEADER true)
\copy (SELECT 'bruto' AS camada, COUNT(*) AS linhas FROM bruto.despesa UNION ALL SELECT 'tratado', COUNT(*) FROM tratado.despesa UNION ALL SELECT 'modelo (fato)', COUNT(*) FROM modelo.fato_despesa UNION ALL SELECT 'regras (ocorrências)', COUNT(*) FROM fila.ocorrencia UNION ALL SELECT 'fila de revisão', COUNT(*) FROM fila.revisao) TO 'saida/contagemcamadas.csv' WITH (FORMAT csv, HEADER true)
\copy (SELECT c.categoria, MAX(k.n_categoria) AS n, round(MAX(k.mad), 4) AS mad, CASE WHEN MAX(k.n_categoria) < 1000 THEN 'amostra pequena' WHEN MAX(k.mad) > 0.015 THEN 'não conforme' WHEN MAX(k.mad) > 0.012 THEN 'conformidade marginal' ELSE 'conforme' END AS leitura FROM regras.benford_categoria k JOIN modelo.dim_categoria c USING (cod_categoria) GROUP BY 1 ORDER BY 2 DESC) TO 'saida/benfordcategoria.csv' WITH (FORMAT csv, HEADER true)
\copy (WITH m AS (SELECT DISTINCT id_linha FROM fila.ocorrencia) SELECT b.categoria, SUM(b.vlr_liquido) AS gasto, COALESCE(SUM(b.vlr_liquido) FILTER (WHERE m.id_linha IS NOT NULL), 0) AS "gasto com indício", round(100.0 * COALESCE(SUM(b.vlr_liquido) FILTER (WHERE m.id_linha IS NOT NULL), 0) / SUM(b.vlr_liquido), 1) AS pct FROM regras.base b LEFT JOIN m USING (id_linha) GROUP BY 1 ORDER BY 3 DESC) TO 'saida/indicioporcategoria.csv' WITH (FORMAT csv, HEADER true)
\copy (SELECT posicao AS "posição", id_linha AS "id linha", regra_amostra AS "regra amostra", regras, categoria, data_emissao AS "data emissão", vlr_liquido AS "valor líquido", url_documento AS "url documento", '' AS "indício confirmado", '' AS "observação" FROM fila.amostra_conferencia ORDER BY posicao) TO 'saida/amostraconferencia.csv' WITH (FORMAT csv, HEADER true)
