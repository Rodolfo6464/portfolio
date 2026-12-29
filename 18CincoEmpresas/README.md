# Cinco empresas, um balanço

Consolidação em Excel de um grupo fictício com cinco empresas, uma delas em dólar e duas com sócios minoritários. Escolhe-se o mês e o balanço do grupo se monta por fórmulas. Somar as cinco empresas dobraria o lucro.

**Ferramentas:** Excel, Python (openpyxl)

## O problema

Um grupo de empresas não é a soma delas: vendas internas, empréstimos entre si e lucro das controladas entram em dobro. A planilha elimina essas partes, encontra o que uma empresa registrou e a outra não, e prova que o resultado está certo.

## Como foi feito

- **Gerar a base**: Lançamentos de 12 meses em partidas dobradas: todo débito tem seu crédito, e cada saldo entre empresas tem a contraparte identificada.
- **Conciliar**: Doze pares de contas comparados. O que não bate aparece em destaque e vira um ajuste documentado.
- **Eliminar**: Quatro grupos de eliminação em colunas separadas: saldos, receitas e custos internos, lucro no estoque e investimento. Cada coluna soma zero.
- **Converter e separar os minoritários**: Dólar em três critérios e parte dos sócios da Logística (20%) e do Varejo (40%).
- **Provar**: O lucro e o patrimônio da holding são levados, passo a passo, até o consolidado.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Consolidação refeita em Python, sem ler as fórmulas | igual em dezembro e em outros cinco meses, com diferença menor que R$ 1 |
| Conferências dentro da planilha | nove testes, situação: ok |
| Meses sem erro plantado | a conciliação não acusa nada de janeiro a novembro |
| Erros de fórmula | nenhum em 1.200 fórmulas |

## Como abrir

Baixe `cincoempresas/CincoEmpresas.xlsx`, abra no Excel e troque o mês na célula amarela da aba Painel. AbraAqui.html mostra os resultados no navegador.

## Imagens

![Cinco empresas, um balanço](imagens/grupo1.png)
![Cinco empresas, um balanço](imagens/grupo2.png)
![Cinco empresas, um balanço](imagens/grupo3.png)
![Cinco empresas, um balanço](imagens/grupo4.png)
![Cinco empresas, um balanço](imagens/grupo5.png)
![Cinco empresas, um balanço](imagens/grupo6.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |
| Azul e preto na planilha | valor digitado e fórmula |
| Célula amarela | o mês, a única célula que precisa ser trocada |

- Formatos: `.xlsx`, `.html`, `.py`, `.csv`.
- Números: 5 empresas, 12 meses, 1.882 linhas de lançamento, 12 pares conciliados, 1.200 fórmulas, nenhuma macro.
- Empresas, valores e erros são fictícios. O câmbio é real.
- Limites: sem imposto diferido sobre o lucro no estoque, fluxo de caixa consolidado nem perda de valor do ágio.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
