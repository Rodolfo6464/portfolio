#!/usr/bin/env bash
# Sobe tudo do zero. Uso: ./carregar.sh            (Docker)
#                         PSQL="psql -h localhost -p 5432 -U postgres -d cota" ./carregar.sh   (Postgres já instalado)
set -euo pipefail
cd "$(dirname "$0")"
for z in dados/*.zip; do [ -e "$z" ] && unzip -o -q "$z" -d dados; done
if [ -z "${PSQL:-}" ]; then
  docker compose up -d
  until docker compose exec -T db pg_isready -U postgres >/dev/null 2>&1; do sleep 1; done
  PSQL="docker compose exec -T -w / db psql -U postgres -d cota"
fi
run() { $PSQL -v ON_ERROR_STOP=1 -q "$@"; }
COLS='"txNomeParlamentar","cpf","ideCadastro","nuCarteiraParlamentar","nuLegislatura","sgUF","sgPartido","codLegislatura","numSubCota","txtDescricao","numEspecificacaoSubCota","txtDescricaoEspecificacao","txtFornecedor","txtCNPJCPF","txtNumero","indTipoDocumento","datEmissao","vlrDocumento","vlrGlosa","vlrLiquido","numMes","numAno","numParcela","txtPassageiro","txtTrecho","numLote","numRessarcimento","datPagamentoRestituicao","vlrRestituicao","nuDeputadoId","ideDocumento","urlDocumento"'
run -f - < sql/01bruto.sql
run -c "CREATE TABLE IF NOT EXISTS public.total_oficial (ano int PRIMARY KEY, linhas bigint, vlr_liquido numeric(16,2)); TRUNCATE public.total_oficial;"
for f in dados/Ano*.csv; do
  ano=$(basename "$f" | grep -o '[0-9]\{4\}')
  echo "carregando $ano"
  run -c "\copy bruto.despesa($COLS) FROM STDIN WITH (FORMAT csv, HEADER true, DELIMITER ';', QUOTE '\"', ENCODING 'UTF8')" < "$f"
  run -c "UPDATE bruto.despesa SET arquivo = $ano WHERE arquivo IS NULL;"
  python3 totaloficial.py "$f" | run -c "\copy public.total_oficial FROM STDIN WITH (DELIMITER ';')"   # contagem independente do banco
done
for s in sql/02tratado.sql sql/03modelo.sql sql/04regras.sql sql/05fila.sql sql/06testes.sql; do
  echo "$s"; run -f - < "$s"
done
run -f - < sql/09exportar.sql
run -c "SELECT * FROM teste.resultado;"
