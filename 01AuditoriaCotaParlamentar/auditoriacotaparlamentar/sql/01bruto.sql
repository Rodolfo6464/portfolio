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
