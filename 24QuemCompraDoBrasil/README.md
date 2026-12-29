# Quem compra do Brasil

Painel em Power BI que mostra de quais países e produtos cada estado depende para exportar, com uma simulação de corte do maior comprador. Em sete estados, um só país compra mais de 40% do que é exportado.

**Ferramentas:** Power BI (DAX, Power Query, PBIP), Python (Polars), API do Comex Stat

## O problema

A balança comercial é divulgada pelo total do país. Para um estado, o que importa é outra coisa: quantos compradores ele tem e o que acontece se o maior deles sair.

## Como foi feito

- **Buscar na API**: Exportação por estado, país e capítulo, de 2019 a novembro de 2026.
- **Montar a estrela**: Duas tabelas de fatos, uma mensal e outra por produto, que dividem estado, país e calendário.
- **Escrever as medidas**: Treze medidas em DAX, como o maior comprador, o índice de concentração e quantos países somam 80%.
- **Simular**: Um parâmetro na tela escolhe o corte, e as medidas refazem a perda de cada estado.
- **Conferir fora do Power BI**: Python calcula os mesmos números, e a tabela para comparar vem na pasta saida.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Soma dos estados e países contra o total da API | igual nos 95 meses |
| Tabela por produto contra a mensal | mesmo total em cada ano, com diferença menor que 0,01% |
| Data dos dados | o Comex Stat informa atualização até novembro de 2026 |
| Referências do painel | um teste confere se todo campo usado existe no modelo |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para o painel:

1. Extraia o projeto em `C:\ProjetosNovos`, para existir `C:\ProjetosNovos\24QuemCompraDoBrasil`. Não abra de dentro do zip.
2. Abra `quemcompradobrasil/painel/QuemCompraDoBrasil.pbip` no Power BI Desktop.
3. Clique em Atualizar.
4. Com o filtro Ano em 2026, os cartões devem mostrar os números de `saida/esperado.csv`.

Para outra pasta, mude o parâmetro Pasta em Transformar dados, Editar parâmetros, com a barra no final.

## Imagens

![Quem compra do Brasil](imagens/comex1.png)
![Quem compra do Brasil](imagens/comex2.png)
![Quem compra do Brasil](imagens/comex3.png)
![Quem compra do Brasil](imagens/comex4.png)
![Quem compra do Brasil](imagens/comex5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.pbip`, `.tmdl`, `.json` (painel), `.csv`, `.py`, `.html`.
- Números: 621 mil linhas, 27 estados, 250 destinos, 97 capítulos, 95 meses, 13 medidas DAX, 3 páginas.
- Valores em dólar, FOB. A simulação de corte é hipotética.
- Limites: o país é o destino declarado no embarque, que pode não ser o consumidor final.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
