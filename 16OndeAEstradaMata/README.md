# Onde a estrada mata

Quais trechos de rodovia federal têm mais risco de morte, separando perigo de azar. Usa os acidentes da PRF de 2007 a novembro de 2026, com teste em sete anos seguidos. Nos sete anos, o risco corrigido apontou melhor os trechos do que contar mortes.

**Ferramentas:** R (data.table, MASS, ggplot2, R Markdown, testthat)

## O problema

Listas de trechos perigosos costumam contar mortes. Só que um único desastre põe um trecho comum no topo, e ele volta ao normal no ano seguinte sem que nada tenha sido feito. Este projeto corrige esse efeito e confere se a correção funciona.

## Como foi feito

- **Unificar 20 arquivos**: A PRF muda formato de data, separador decimal e colunas ao longo dos anos. Linhas repetidas até 2016 foram retiradas.
- **Dividir a malha em trechos de 10 km**: 6.856 trechos com algum acidente desde 2017, inclusive os que não tiveram mortes.
- **Estimar o risco**: Regressão binomial negativa com acidentes, feridos graves, colisões frontais, tipo de pista e área urbana, combinada com as mortes de cada trecho por bayes empírico.
- **Testar no ano seguinte**: De 2020 a 2026, o modelo usa três anos e é cobrado no quarto, contra duas regras simples.
- **Explicar a gravidade**: Regressão logística com 472.667 acidentes de 2019 a 2025 e erro padrão agrupado por rodovia e estado.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Mortes na base por acidente e na base por pessoa | iguais nos dez anos conferidos, de 2017 a 2026 |
| Binomial negativa e bayes refeitos em Python | mesmo parâmetro de dispersão (4,19) e mesmas mortes capturadas em 2026 |
| Logística refeita em Python | mesmas razões de chance e intervalos até a terceira casa |
| Teste sem ver o futuro | um teste altera o ano de avaliação e confirma que o risco estimado não muda |

## Como abrir

Baixe e abra AbraAqui.html no navegador: tem o mapa e os gráficos. O relatório com código está em `ondeaestradamata/relatorio.html`. Para rodar, na pasta ondeaestradamata: `Rscript analise.R` e `Rscript gerarpagina.R`; os dados limpos já vêm na pasta.

## Imagens

![Onde a estrada mata](imagens/estrada1.png)
![Onde a estrada mata](imagens/estrada2.png)
![Onde a estrada mata](imagens/estrada3.png)
![Onde a estrada mata](imagens/estrada4.png)
![Onde a estrada mata](imagens/estrada5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.html`, `.R`, `.Rmd`, `.rds`, `.csv`.
- Números: 2,3 milhões de acidentes de 2007 a novembro de 2026; 698 mil usados nos modelos; 6.856 trechos de 10 km.
- Limites: não há volume de tráfego por trecho; os efeitos são associações, não causas; a PRF conta mortes no local.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
