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
