# Loja TechNova

A TechNova é uma loja fictícia de periféricos de informática, criada para demonstrar minhas habilidades. O painel mostra por que ela cresceu 11% em 2025 e ficou menos rentável: o desconto médio subiu de 8,4% para 11,3% e a margem caiu de 33,0% para 27,6%.

**Ferramentas:** Power BI, DAX, Power Query, Excel

## O problema

A loja vendeu 11% a mais em 2025 e ganhou menos. Eu precisava mostrar onde a margem estava escapando, e a resposta estava no desconto: subiu de 8,4% para 11,3% enquanto a margem caiu de 33,0% para 27,6%.

## Como foi feito

- **Star schema**: Vendas e metas como fatos, cinco dimensões e uma tabela auxiliar só para o mapa, com os estados no formato que o visual reconhece. O calendário foi criado em DAX.
- **33 medidas DAX**: Organizadas em oito pastas: comparação com o ano anterior, acumulado do ano, variação de margem em pontos percentuais, atingimento de meta e ranking de vendedores.
- **Power Query**: Promoção de cabeçalhos e definição de tipos em cada tabela da base em Excel, para o modelo receber os dados já no formato certo.
- **Dispersão desconto x margem**: Na página de performance, um gráfico de bolhas cruza desconto e margem por vendedor, colorido por equipe. Ele mostra quem vende com desconto alto e margem baixa, que é onde a conversa precisa começar.

## Como abrir

Baixe LojaTechNova.pbix (botão Download na página do arquivo) e abra no Power BI Desktop, gratuito para Windows. As imagens das páginas estão na pasta imagens.

## Imagens

![Loja TechNova](imagens/lojatechnova1.png)
![Loja TechNova](imagens/lojatechnova2.png)
![Loja TechNova](imagens/lojatechnova3.png)
![Loja TechNova](imagens/lojatechnova4.png)

## Cores, formatos e números

Tema do Power BI: Vinho Bege Verde.

| Cor | Uso |
|---|---|
| `#6B2737` vinho escuro | títulos e cabeçalhos |
| `#8E4A5A` vinho | primeira série e destaque de tabela |
| `#2F4F3E` verde escuro | números grandes dos cartões |
| `#6E8B6B` verde / `#A14A5B` vinho claro | bom / ruim |
| `#FFFDF9` e `#E8D9C5` | fundo |

- Formatos: `.pbix` (Power BI Desktop), `.png`.
- Números: vendas +11% em 2025; desconto médio de 8,4% para 11,3%; margem de 33,0% para 27,6% (variação em pontos percentuais); 33 medidas DAX.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
