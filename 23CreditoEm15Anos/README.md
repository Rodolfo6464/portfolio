# Crédito em 15 anos

Onde e em que tipo de crédito a inadimplência das pessoas piora. Uso, em PostgreSQL, 242 séries mensais do Banco Central, refeitas a partir das partes até bater com o total publicado. A taxa foi de 3,75% para 6,26% em dois anos, e o crédito rural explica 37% dessa alta com 12% da carteira.

**Ferramentas:** SQL (PostgreSQL), Python

## O problema

A notícia traz a taxa média. Este projeto abre a média: qual modalidade empurrou, em que estado está pior e se alguma delas avisa antes.

## Como foi feito

- **Baixar da fonte**: 242 séries da API do Banco Central, com 63 mil valores.
- **Montar as carteiras**: Cada recorte ganha saldo, taxa e valor em atraso no mesmo mês.
- **Refazer os totais**: As partes têm de somar o número publicado antes de qualquer análise.
- **Decompor a piora**: Efeito taxa e efeito peso de cada modalidade, com funções de janela.
- **Testar o aviso antecipado**: Correlação com defasagem de até 12 meses, em dois períodos separados.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Saldo do crédito livre a pessoas, somado por modalidade (%) | maior diferença de 0,0012 em 237 meses |
| Taxa do crédito livre a pessoas, refeita por modalidade (pontos) | maior diferença de 0,0077 em 189 meses |
| Soma dos 27 estados contra as cinco regiões, em saldo (%) | maior diferença de 0,0024 em 274 meses |
| Taxa dos estados, pessoas e empresas contra o total publicado, desde 2012 (pontos) | maior diferença de 0,20 em 178 meses |
| Taxas de novembro de 2026 contra a imprensa | total 5,2%, livre 6,8% e livre a pessoas 8,4%, iguais ao [divulgado](https://nn1.com.br/2026/12/28/inadimplencia-no-credito-livre-bate-recorde-e-chega-a-6-8-em-novembro-aponta-bc) |
| Decomposição refeita em Python | igual ao SQL |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para rodar, com um PostgreSQL ligado, na pasta creditoem15anos: `pip install -r requirements.txt` e `python carregar.py`.

## Imagens

![Crédito em 15 anos](imagens/credito1.png)
![Crédito em 15 anos](imagens/credito2.png)
![Crédito em 15 anos](imagens/credito3.png)
![Crédito em 15 anos](imagens/credito4.png)
![Crédito em 15 anos](imagens/credito5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.sql`, `.py`, `.csv`, `.csv.gz`, `.html`, `compose.yml`.
- Números: 242 séries, 63 mil valores, 17 modalidades, 27 estados. Modalidades de março de 2011 a novembro de 2026; estados de 2004 a outubro de 2026.
- O programa recria os esquemas `chegada` e `credito` do banco escolhido.
- Limites: em 2025 mudou a regra contábil de baixa, e parte da alta vem dela. A API não tem inadimplência rural por estado.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
