# Quanto custa um atraso de entrega

Quanto o atraso de entrega custa em avaliações e recompra, e onde agir. Base pública da Olist (cerca de 100 mil pedidos, 2016 a 2018).

## Rodar
```
pip install -r requirements.txt
jupyter notebook custodoatraso.ipynb      # Kernel > Restart & Run All
python -m pytest -q                       # 16 testes, inclui rodar o notebook do zero
```
O notebook cria o banco SQLite em `banco/olist.db` a partir de `dados/`.

## Estrutura
| Arquivo | Conteúdo |
|---|---|
| custodoatraso.ipynb | Notebook: carga, relacionamentos, nota, efeito ajustado, recompra, coortes, RFM, cenários, onde agir, 11 gráficos |
| atraso.py | Funções: carga do banco, relacionamentos, faixas, efeito estratificado, regressão, proporções, RFM, cenários |
| sql/00indices.sql | Índices das chaves |
| sql/01basepedido.sql | Base do pedido: atraso, nota (última avaliação), item principal com ROW_NUMBER |
| sql/02basecliente.sql | Base do cliente: ROW_NUMBER, LEAD e recompra em 180 dias por customer_unique_id |
| sql/03coorte.sql | Coortes de recompra com FIRST_VALUE |
| sql/04rotas.sql | Rotas e vendedores com RANK e soma acumulada |
| tests/testatraso.py | Testes das consultas (banco com casos conhecidos), das funções e do notebook |
| dados/ | 8 CSVs da Olist (nomes sem "_"; o código aceita também os nomes oficiais) |

## Definições
- Atraso = dias entre a entrega real e a prometida (positivo = atrasou). Só pedidos entregues de jan/2017 a ago/2018 (pontas incompletas fora).
- Cliente = customer_unique_id (customer_id muda a cada pedido).
- Recompra = novo pedido em até 180 dias após o primeiro.

## Resultado
- Nota média: 4,29 no prazo; 3,29 com 1 a 3 dias de atraso; 1,72 com 15 dias ou mais. 54% dos atrasados recebem nota 1, contra 7% no prazo.
- Comparando pedidos parecidos (UF, categoria, frete, valor): 1 a 3 dias tiram 1,0 ponto; 8 dias ou mais, cerca de 2,5 pontos.
- Recompra em 180 dias: 1,63% no prazo x 1,32% atrasado (valor-p 0,06). Recompra rara demais para concluir; o efeito mensurável está na nota.
- Cenários (hipotéticos): cortar 50% dos atrasos recupera até R$ 2 mil por ano em recompra nesta amostra.
- Onde agir: rota SP>RJ (14,2% de atraso, 17,6% de todos os atrasos); 98 de 2.935 vendedores (3,3%) somam metade dos pedidos atrasados; AL, MA, SE, PI e CE com as maiores taxas.

## Ressalvas
- Associação, não causa. Um teste A/B (por exemplo, prazo prometido mais folgado ou frete expresso em parte das rotas) confirmaria o efeito.
- Amostra pública da Olist, não o marketplace inteiro; premissas dos cenários são hipotéticas.

## Dados
Olist, Brazilian E-Commerce Public Dataset (Kaggle), licença CC BY-NC-SA 4.0: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
