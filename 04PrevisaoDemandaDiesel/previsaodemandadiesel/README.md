# Previsão de demanda de diesel no RN

Previsão das vendas de diesel no RN para os próximos 3 meses, com margem de erro, comparada com a regra "igual ao ano passado".

## Rodar
```
pip install -r requirements.txt
jupyter notebook previsaodieselrn.ipynb      # Kernel > Restart & Run All
python -m pytest -q                            # 17 testes, inclui rodar o notebook do zero
python -m pytest -q -m "not slow"              # só as funções (rápido)
```

## Estrutura
| Arquivo | Conteúdo |
|---|---|
| previsaodieselrn.ipynb | Notebook: carga, conferência, exploração, teste no passado, métricas, estoque, previsão, 15 gráficos |
| previsao.py | Funções: ler, serie, igual_ano_passado, media_3_meses, ets, sarima, teste_no_passado, metricas, cobertura, estoque_seguranca |
| tests/testprevisao.py | Testes das funções, da conferência com a ANP, de vazamento de dados e do notebook inteiro |
| img/ | 15 gráficos |
| saida/ | Tabelas de resultado |

## Dados
ANP, vendas pelas distribuidoras (m³), mensal por UF e produto, 1990 a set/2026.
https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/vendas-de-derivados-de-petroleo-e-biocombustiveis
- `dados/vendascombustiveism319902025.csv`: série principal
- `dados/vendascombustiveissegmentom3.csv`: conferência (soma dos segmentos = total, 177 meses, diferença zero)

## Método
1. Referências: igual ao ano passado, média dos últimos 3 meses.
2. Modelos: ETS (tendência amortecida, sazonalidade multiplicativa) e SARIMA(0,1,1)(0,1,1)12.
3. Teste no passado com origem móvel: 92 origens (jan/2019 a ago/2026), horizonte de 3 meses, só dados até a origem.
4. Métricas: MAE, WAPE, viés; cobertura dos intervalos de 80% e 95%.
5. Estoque de segurança = z(95%) × desvio do erro de 1 mês, com premissas hipotéticas.

## Resultado
| Método | WAPE | Viés |
|---|---|---|
| ETS | 7,1% | -0,3% |
| SARIMA | 7,4% | -0,2% |
| Igual ao ano passado | 7,9% | -1,6% |
| Média 3 meses | 9,0% | -0,4% |

- O ETS ganha da referência por 0,8 p.p. de WAPE e reduz o estoque de segurança em cerca de 21% (premissas hipotéticas).
- Previsão out-dez/2026: 147,1 mil m³ no RN.
- Intervalos conservadores: 91% dos meses no intervalo de 80% e 97% no de 95%.

## Ressalvas
- Vendas registradas onde a distribuidora declara, não necessariamente onde o diesel é consumido.
- Mudança do teor de biodiesel ao longo do tempo; greve de 2018 e pandemia de 2020 estão no teste.
- Premissas de custo e participação de mercado são hipotéticas.

## Saídas
| Gráfico | Pergunta |
|---|---|
| 01previsaoxreal | Quanto vai vender em out-dez/2026? |
| 02placar | Qual método erra menos? |
| 03testenopassado | Como cada método teria previsto desde 2019? |
| 04estoquedeseguranca | Quanto estoque cada método exige? |
| 05historicoanual | Como as vendas evoluíram desde 1990? |
| 06mapadecalor | Quais meses vendem mais em cada ano? |
| 07sazonalidade | Quanto cada mês foge da média? |
| 08decomposicao | Tendência, sazonalidade e meses atípicos |
| 09rnnordestebrasil | O RN cresce como o Nordeste e o Brasil? |
| 10segmentos | Posto, TRR ou consumidor final? |
| 11erroporhorizonte | O erro cresce com o horizonte? |
| 12distribuicaodoserros | Os erros se concentram perto de zero? |
| 13erroporano | O vencedor ganha todo ano? |
| 14coberturadosintervalos | Os intervalos acertam o que prometem? |
| 15estoquexniveldeservico | Quanto custa subir o nível de serviço? |
