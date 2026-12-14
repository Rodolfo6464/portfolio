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
