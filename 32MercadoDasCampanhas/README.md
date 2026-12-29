# O mercado das campanhas

Quem vende para as campanhas eleitorais. São R$ 6,3 bilhões gastos em 5.569 cidades em 2024, cruzados em PostgreSQL com a data de abertura das 163 mil empresas que receberam. No país, só o anúncio em rede social é concentrado; na cidade, contabilidade e advocacia é que são.

**Ferramentas:** SQL (PostgreSQL), Python, DuckDB

## O problema

A prestação de contas mostra quanto cada candidato gastou. Quem recebeu fica escondido em 4,5 milhões de linhas. Este projeto olha para o outro lado do balcão.

## Como foi feito

- **Ler as contas**: 4,5 milhões de linhas do TSE, de todas as cidades.
- **Ligar à Receita**: Data de abertura das empresas, buscada entre 74,8 milhões de estabelecimentos do cadastro de dezembro de 2026.
- **Tirar os nomes**: Antes de carregar no banco, tudo vira número.
- **Reunir 9 mercados**: Expressões regulares juntam os tipos de despesa do TSE.
- **Medir no país e na cidade**: Funções de janela calculam parte das maiores, índice de concentração e rivais em comum.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Facebook contra a imprensa | R$ 199 milhões em anúncios; a [notícia](https://www.infomoney.com.br/politica/facebook-foi-a-empresa-que-mais-recebeu-verbas-eleitorais-em-2024/) fala em quase R$ 200 milhões |
| Empresas ligadas à Receita | 99,9% das empresas e 99,99% do valor |
| Concentração, rivais, idade e abertura | refeitas em DuckDB e Python, iguais |
| Arquivos sem nome nem documento | um teste confere os cabeçalhos |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para rodar, com um PostgreSQL ligado, na pasta mercadodascampanhas: `pip install -r requirements.txt` e `python carregar.py`.

## Imagens

![O mercado das campanhas](imagens/campanha1.png)
![O mercado das campanhas](imagens/campanha2.png)
![O mercado das campanhas](imagens/campanha3.png)
![O mercado das campanhas](imagens/campanha4.png)
![O mercado das campanhas](imagens/campanha5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.sql`, `.py`, `.csv`, `.csv.gz`, `.html`, `compose.yml`.
- Números: 4,5 milhões de linhas, 163 mil empresas, 5.569 cidades, 9 mercados.
- Os arquivos originais (1,3 GB do TSE e 5 GB da Receita) não vêm no zip. O começo de `preparar.py` diz quais são.
- O programa recria os esquemas `chegada` e `campanha` do banco escolhido.
- Limites: empresa nova ou repetida não é irregularidade. Só entram gastos de candidatos, não de partidos.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
