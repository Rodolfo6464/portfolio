# Quem ganha menos pelo mesmo trabalho

Quanto da diferença de renda entre homens e mulheres, e entre brancos e negros, some ao comparar pessoas parecidas. Usa os microdados da PNAD Contínua do terceiro trimestre de 2026. A mulher ganha 7% menos por hora na conta simples e 15% menos entre pessoas parecidas.

**Ferramentas:** R (data.table, survey, fixest, testthat), DuckDB na leitura

## O problema

A diferença de renda que sai na notícia mistura quem estuda mais, quem trabalha mais horas e quem mora em lugar mais caro. Este projeto compara pessoas parecidas e mostra o que sobra.

## Como foi feito

- **Ler os microdados**: 533 mil pessoas em arquivo de largura fixa; 238 mil com renda do trabalho.
- **Conferir com o IBGE**: Antes de qualquer modelo, a média tem de bater com a publicada.
- **Comparar em seis passos**: Regressão ponderada do logaritmo da renda por hora, com uma característica a mais por vez.
- **Separar as causas**: Decomposição de Gelbach, prima da Oaxaca-Blinder, que não muda com a ordem dos passos.
- **Medir a margem de erro**: Respeita o sorteio por conjuntos de domicílios, e não trata cada pessoa como independente.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Renda média contra o publicado | R$ 3.676, R$ 4.038 dos homens e R$ 3.197 das mulheres, iguais à tabela 5436 |
| Margem de erro da média | coeficiente de variação de 0,7%, 0,8% e 0,7%, igual ao publicado |
| Margem do modelo com os pesos replicados do IBGE | 0,43 pontos contra 0,44 para as mulheres, no modelo completo |
| Regressão refeita com outros dois pacotes | survey, em dois estados: mesmo coeficiente e margem; fixest, na base toda: mesmo coeficiente |
| Decomposição | as partes somam a diferença total |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para rodar, na pasta mesmotrabalho: `Rscript analise.R` e `Rscript gerarpagina.R`. Os dados já vêm na pasta.

## Imagens

![Quem ganha menos pelo mesmo trabalho](imagens/salario1.png)
![Quem ganha menos pelo mesmo trabalho](imagens/salario2.png)
![Quem ganha menos pelo mesmo trabalho](imagens/salario3.png)
![Quem ganha menos pelo mesmo trabalho](imagens/salario4.png)
![Quem ganha menos pelo mesmo trabalho](imagens/salario5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.R`, `.csv`, `.csv.gz`, `.json`, `.html`.
- Números: 533 mil pessoas lidas, 221 mil nos modelos, mais de 400 ocupações, 27 estados, 200 pesos replicados.
- Os pesos replicados (145 MB) não vêm no zip: `baixar.R` e `preparar.R` os refazem.
- Limites: o que sobra não prova discriminação, e o que é explicado não prova que ela não existe.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
