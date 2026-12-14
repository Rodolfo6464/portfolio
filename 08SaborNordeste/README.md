# Sabor do Nordeste

Sabor do Nordeste Distribuidora é uma empresa fictícia de alimentos regionais. O painel em Power BI cobre 4.000 vendas de 2024 e 2025: o faturamento cresceu 13,3% em 2025, a margem ficou estável em 39% e as metas foram atingidas em 88,5%.

**Ferramentas:** Power BI, DAX, Power Query, Excel

## O problema

A diretoria viu o faturamento crescer, mas queria saber se o crescimento vinha com lucro, quais regiões, produtos e canais rendem mais e se os vendedores batem a meta mensal.

## Como foi feito

- **Star schema**: fVendas e fMetas como fatos e quatro dimensões: cliente, produto, vendedor e calendário. A base vem de um Excel lido pelo Power Query.
- **15 medidas DAX**: Organizadas em quatro pastas: KPIs, Tempo (ano anterior e crescimento), Qualidade (desconto, devolução e cancelamento) e Metas.
- **Quatro páginas**: Executivo, Produtos, Clientes e Vendedores, com navegação por botões na barra lateral e segmentações de ano e região sincronizadas.
- **Formato PBIP**: Além do .pbix, o projeto está salvo em pasta (pbip/), com o modelo em TMDL e o relatório em JSON, para versionar no Git.

## Como abrir

Baixe SaborNordeste.pbix e abra no Power BI Desktop, gratuito para Windows. Para usar a versão em pasta, abra pbip/SaborNordeste.pbip e aponte o parâmetro CaminhoExcel para kit/CaseSaborNordestePowerBI.xlsx (Transformar dados > Gerenciar parâmetros). O passo a passo da montagem está em kit/GuiaMontagem.md.

## Cores, formatos e números

Tema do Power BI: Futurista BW (kit/temafuturistabw.json), preto e branco.

| Cor | Uso |
|---|---|
| `#000000` preto | fundo das páginas |
| `#FFFFFF` branco | série principal, valores dos cartões, textos |
| `#A6A6A6`, `#6E6E6E`, `#D9D9D9` | demais séries, em tons de cinza |
| `#BFBFBF` | títulos dos visuais |
| `#8C8C8C` | rótulos e valor neutro |
| `#262626` | fundo do medidor de meta |

| Formato | Exemplo |
|---|---|
| Moeda `R$ #,0` | R$ 882.982 |
| Percentual `0,0%` | 39,0% |
| Inteiro `#,0` | 1.854 |
| Variação anual | ▲ 13,3% |

- Formatos: `.pbix`, `.pbip` (TMDL e JSON), `.xlsx`, `.json` (tema), `.png` (fundos).
- Números: faturamento de R$ 779 mil em 2024 e R$ 883 mil em 2025 (+13,3%); margem de 39,3% e 39,0%; ticket médio de R$ 428 para R$ 476; representantes com 51,5% do faturamento; devolução de 4,7% e cancelamento de 3,5% dos pedidos; 88,5% da meta de R$ 1,88 milhão no período.
- Empresa e dados fictícios. Faturamento e lucro consideram só pedidos entregues.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
