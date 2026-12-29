# Obra sob pressão

Planilha que separa o estouro do orçamento de uma obra em três causas: material, mão de obra e atraso. Usa o custo do metro quadrado do IBGE, mês a mês, nos 27 estados. Reserva de 5% cobre 62% das obras simuladas no prazo e só 12% das que atrasam quatro meses.

**Ferramentas:** Excel, Python na montagem e na conferência

## O problema

Quando uma obra estoura, cada um culpa uma coisa. A planilha separa quanto foi preço de material, quanto foi salário e quanto foi atraso, e mostra que tamanho de reserva teria bastado.

## Como foi feito

- **Buscar o preço**: Custo do metro quadrado do SINAPI, de janeiro de 2017 a novembro de 2026.
- **Montar a obra**: Dez etapas com começo, fim e peso em material e em mão de obra.
- **Pagar mês a mês**: O que foi feito em cada mês é pago pelo preço daquele mês.
- **Separar as causas**: Primeiro a obra no prazo com preço real; depois, o que o atraso acrescenta.
- **Repetir em outras épocas**: A planilha refaz a obra para cada mês de começo e para os 27 estados.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Planilha contra Python | iguais nas escolhas gravadas e em outras cinco, recalculadas |
| Sete testes dentro da planilha | todos ok, como custo por causa contra soma dos meses |
| Material mais mão de obra contra o total do IBGE | iguais em todos os estados e meses |
| Preço parado | o estouro dá zero, como deve |

## Como abrir

AbraAqui.html mostra os resultados no navegador. A planilha é `obrasobpressao/ObraSobPressao.xlsx`: mude as células amarelas da aba Painel.

## Imagens

![Obra sob pressão](imagens/obra1.png)
![Obra sob pressão](imagens/obra2.png)
![Obra sob pressão](imagens/obra3.png)
![Obra sob pressão](imagens/obra4.png)
![Obra sob pressão](imagens/obra5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |
| Fundo amarelo e fonte azul, no Excel | célula para preencher |

- Formatos: `.xlsx`, `.py`, `.csv`, `.json`, `.html`.
- Números: 119 meses, 27 estados, dez etapas, 2.754 obras simuladas no prazo, mais de 3 mil fórmulas, sem macro.
- Obra, etapas, prazo e canteiro são hipotéticos. Preços são do IBGE.
- Limites: não mede erro de quantidade, mudança de projeto nem desperdício.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
