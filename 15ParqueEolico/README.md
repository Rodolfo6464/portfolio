# Parque eólico no RN

Modelo financeiro em Excel de um parque eólico hipotético de 60 MW. Os cortes de geração são os que as usinas do estado sofreram de verdade em 2026. O corte médio do RN derruba o retorno do acionista de 12% para 2% ao ano.

**Ferramentas:** Excel, Python (openpyxl, NumPy)

## O problema

O projeto [14](../14VentoJogadoFora) mostrou que as eólicas do RN perderam 26% da energia possível em 2026. Este traduz isso em dinheiro: quanto corte um parque novo aguenta e que preço compensaria.

## Como foi feito

- **Trazer o corte real**: Percentis de corte por usina, do projeto [O vento jogado fora](https://github.com/Rodolfo6464/portfolio), viram cinco cenários.
- **Montar o fluxo**: Dois anos de obra e vinte de operação: energia, receita, impostos do lucro presumido, dívida em parcelas iguais e fluxo do acionista.
- **Descer ao mês**: O primeiro ano é aberto por mês, porque o corte se concentra na época de mais vento.
- **Testar 50 combinações**: Cada combinação de corte com preço ou prazo é um fluxo completo na aba Grade, com fórmula viva, sem macro nem tabela de dados.
- **Achar o limite**: O corte máximo sai de uma fórmula fechada, e a planilha confirma que ele leva exatamente ao retorno exigido.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Modelo refeito em Python, sem ler as fórmulas | igual nas 50 combinações, no fluxo ano a ano e no corte máximo |
| Conferências dentro da planilha | oito testes, situação: ok |
| Troca de cenário | os cinco cenários recalculados e comparados com o Python |
| Erros de fórmula | nenhum em mais de 2.200 fórmulas |

## Como abrir

Baixe `parqueeolico/ParqueEolicoRN.xlsx`, abra no Excel e troque o cenário na célula amarela da aba Resumo. AbraAqui.html mostra os resultados no navegador.

## Imagens

![Parque eólico no RN](imagens/parque1.png)
![Parque eólico no RN](imagens/parque2.png)
![Parque eólico no RN](imagens/parque3.png)
![Parque eólico no RN](imagens/parque4.png)
![Parque eólico no RN](imagens/parque5.png)
![Parque eólico no RN](imagens/parque6.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |
| Azul, preto e verde na planilha | valor digitado, fórmula e vínculo com outra aba |
| Célula amarela | a única que precisa ser trocada |

- Formatos: `.xlsx`, `.html`, `.py`, `.csv`.
- Números: 53 usinas, 5 cenários, 50 combinações, mais de 2.200 fórmulas, nenhuma macro.
- Hipóteses: parque de 60 MW, R$ 270 por MWh, dívida em 16 anos, corte igual ao de 2026 por toda a vida, nenhum ressarcimento.
- Limites: valores reais, sem inflação, reforma tributária, capital de giro nem desmontagem. Não é recomendação de investimento.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
