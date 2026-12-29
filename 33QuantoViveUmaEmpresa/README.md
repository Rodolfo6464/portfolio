# Quanto tempo vive uma empresa

Quanto tempo as empresas abertas no Rio Grande do Norte desde 2015 continuam de pé, contando também as que ainda estão abertas. Usa o cadastro de CNPJ da Receita Federal. Metade dos MEIs fecha em cerca de quatro anos.

**Ferramentas:** R (survival, data.table, testthat), Python e DuckDB na preparação

## O problema

Dizer que tantos por cento das empresas fecham em cinco anos depende do que se chama de fechar. Este projeto mostra a curva inteira e quanto a definição muda a resposta.

## Como foi feito

- **Separar o RN**: 501 mil matrizes abertas desde 2015, tiradas de 75 milhões de estabelecimentos. Ficam 466 mil sem associações, igrejas, condomínios e órgãos públicos.
- **Tirar a identificação**: Sem nome e sem CNPJ; só um número de ordem.
- **Definir o fechamento**: Duas regras: só a baixa, ou a baixa e a inapta.
- **Estimar a curva**: Kaplan-Meier, que aproveita o tempo de quem ainda está aberto.
- **Comparar com o publicado**: O recorte do Sebrae refeito com os mesmos dados.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Contra o Sebrae | 44,5% contra 43,6% publicados, com 153.375 contra 152.330 empresas |
| Curvas refeitas em Python, sem pacote | 960 pontos, todos iguais até a terceira casa |
| Vida plantada em dados simulados | mediana de 60 meses recuperada com mais de 60% ainda abertas |
| Conta feita no papel | quatro empresas, mesmo resultado |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para rodar, na pasta quantoviveumaempresa: `Rscript analise.R` e `Rscript gerarpagina.R`. Os dados já vêm na pasta.

## Imagens

![Quanto tempo vive uma empresa](imagens/empresa1.png)
![Quanto tempo vive uma empresa](imagens/empresa2.png)
![Quanto tempo vive uma empresa](imagens/empresa3.png)
![Quanto tempo vive uma empresa](imagens/empresa4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.R`, `.py`, `.csv`, `.csv.gz`, `.html`.
- Números: 501 mil empresas, 12 anos de aberturas, 960 pontos de curva conferidos em outra linguagem.
- Os arquivos originais da Receita (cerca de 7 GB) não vêm no zip; `preparar.py` diz quais são.
- Limites: vale para o CNPJ, não para a loja. O cadastro não diz por que a empresa fechou.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
