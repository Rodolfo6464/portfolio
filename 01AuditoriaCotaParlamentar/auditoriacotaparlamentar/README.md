# Auditoria da Cota Parlamentar 2023-2025

Fila de revisão de despesas da Cota Parlamentar (CEAP), em PostgreSQL. Resultado = indício para revisão, não irregularidade.
Material público sem nome de parlamentar e sem partido (ids anônimos `DEP0000`).

## Rodar
Coloque `Ano-2023.csv.zip`, `Ano-2024.csv.zip` e `Ano-2025.csv.zip` em `dados/` (fonte: https://www.camara.leg.br/cotas/).

Windows (Docker Desktop + Python):
```
powershell -ExecutionPolicy Bypass -File .\carregar.ps1
docker compose exec -T db psql -U postgres -d cota -f /sql/07analises.sql
```
Linux/Mac (Docker + Python): `./carregar.sh`
Postgres já instalado: `PSQL="psql -h localhost -U postgres -d cota" ./carregar.sh`

Conferência manual: a amostra sai em `saida/amostraconferencia.csv`. Copie para `saida/conferenciamanual20.csv`, preencha `indício confirmado` (S/N) e rode
`docker compose exec -T db psql -U postgres -d cota -f /sql/08conferencia.sql`. Esse arquivo tem links que identificam o parlamentar: não publicar.

Imagens: `python gerarimagens.py`.

O id anônimo usa um sal aleatório gerado na primeira carga e guardado só no banco local.

## Camadas
| Arquivo | Conteúdo |
|---|---|
| sql/00cargaarquivo.sql | Carga de um ano (usado pelo carregar.ps1) |
| sql/01bruto.sql | CSV oficial sem alteração |
| sql/02tratado.sql | Tipos, documento só dígitos, liderança e compensação marcadas |
| sql/03modelo.sql | fato_despesa + dim_parlamentar (anônima), dim_fornecedor, dim_categoria, dim_tempo |
| sql/04regras.sql | 9 regras (views) |
| sql/05fila.sql | Nota de risco, fila, amostra de 20 casos, taxa de falso positivo |
| sql/06testes.sql | Totais contra o arquivo oficial e integridade |
| sql/07analises.sql | Análises e EXPLAIN antes/depois do índice |
| sql/08conferencia.sql | Carga da conferência manual e taxa de falso positivo |
| sql/09exportar.sql | Exporta as tabelas de saida/ (rodado pelo carregar) |

## Regras
| Regra | Indício | Peso |
|---|---|---|
| R01 | Mesmo documento em pedidos de reembolso distintos, soma acima do valor do documento | 3 |
| R02 | Mesmo documento em parlamentares diferentes | 2 |
| R03 | Valor acima do normal da categoria (z robusto mediana/MAD > 5 e percentil 99) | 2 |
| R04 | Um fornecedor com mais de 80% da categoria no ano (mín. R$ 30 mil) | 1 |
| R05 | Fornecedor PJ de um único parlamentar (mais de R$ 100 mil) | 1 |
| R06 | Emissão em fim de semana em categorias de expediente | 1 |
| R07 | Fornecedor fora da Lei de Benford (100+ documentos, MAD > 0,03) | 0,5 |
| R08 | 3 ou mais documentos do mesmo fornecedor no mesmo dia | 1,5 |
| R09 | CNPJ/CPF com dígito inválido | 2 |

Fila: ordem por nota (soma dos pesos) x valor em risco.

## Técnicas de SQL
| Técnica | Onde |
|---|---|
| CTE | 04 (R03, R04, R07), 05 |
| JOIN / LEFT JOIN | 03 fato_despesa, 04 regras.base |
| ROW_NUMBER | 04 R01, 05 posição da fila, 03 dim_fornecedor |
| RANK | 04 R04, 07 A2 |
| DENSE_RANK | 07 A2 |
| PERCENT_RANK | 04 R03 |
| LAG | 07 A3 |
| Soma acumulada | 05 vlr_em_risco_acumulado, 07 A3 |
| percentile_cont (mediana, MAD) | 04 R03 |
| FILTER / ROLLUP | 06, 07 A1, 08 taxa de falso positivo |
| NULLIF / COALESCE | 02, 04 |
| COUNT x COUNT(col) com NULL | 07 A6 |
| Função PL/pgSQL | 03 doc_valido |
| Views comentadas | 04 |
| Índice + EXPLAIN ANALYZE | 07 A7 |

## Arquivos de saída
| Arquivo | Conteúdo |
|---|---|
| saida/resumoregra.csv | Valor em risco por regra |
| saida/filatop100.csv | 100 primeiras posições da fila (anônima) |
| saida/indicioporcategoria.csv | Gasto com indício por categoria |
| saida/benfordcategoria.csv | Diagnóstico de Benford por categoria |
| saida/contagemcamadas.csv | Linhas em cada etapa |
| saida/testes.csv | Testes |
| img/ | Gráfico da fila e caminho dos dados (`python gerarimagens.py`) |

## Testes (saida/testes.csv)
Total líquido e linhas por ano iguais ao arquivo oficial (2023: R$ 245.526.552,41; 2024: R$ 250.384.311,66; 2025: R$ 240.347.478,45).
T04 é aviso esperado: em telefonia e auxílio-moradia o líquido difere de documento menos glosa.

## Referências
Operação Serenata de Amor. UFPE, Lei de Benford na Cota Parlamentar: https://cin.ufpe.br/~tg/2021-2/tg_SI/TG_rfsj.pdf
