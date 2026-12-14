# Auditoria da Cota Parlamentar

674 mil despesas públicas da Cota Parlamentar (2023–2025) auditadas em PostgreSQL. Nove regras de risco geram uma fila de revisão com 53 mil despesas, sem nomes nem partidos. Resultado é indício para revisão, não irregularidade.

**Ferramentas:** SQL, PostgreSQL, Python

## O problema

São 674 mil despesas públicas em três anos. Ninguém revisa isso linha a linha, então criei regras de negócio que ordenam uma fila: quem revisa começa pelo que tem mais risco.

## Como foi feito

- **Modelagem em camadas**: Bruto, tratado e modelo dimensional com uma fato e quatro dimensões, sem perder nenhuma das 674.753 linhas dos arquivos oficiais.
- **Nove regras com peso**: Documento reembolsado mais de uma vez, mesmo documento em parlamentares diferentes, valor fora do normal da categoria, concentração em fornecedor, fornecedor exclusivo, fim de semana, Lei de Benford, vários documentos no mesmo dia e CNPJ/CPF inválido. A soma dos pesos ordena a fila.
- **Funções de janela**: ROW_NUMBER e RANK para duplicidades e rankings, LAG para comparar com a despesa anterior, PERCENT_RANK e DENSE_RANK para posicionar valores e soma acumulada para medir concentração.
- **Mediana e MAD**: Para achar valor fora do padrão, troquei média e desvio padrão, que distorcem com valores extremos, por mediana e MAD com percentile_cont por categoria. É mais robusto para gasto público, que tem cauda longa.
- **Validação e desempenho**: Função PL/pgSQL que valida o dígito de CNPJ e CPF, totais por ano conferidos contra o arquivo oficial, FILTER e ROLLUP nos resumos e índices medidos com EXPLAIN ANALYZE.

## Como abrir

Abra AbraAqui.html no navegador para ver o resumo e os gráficos. Para rodar a auditoria: entre em auditoriacotaparlamentar e siga o README de lá (PostgreSQL via Docker com compose.yml e o script carregar).

## Imagens

![Auditoria da Cota Parlamentar](imagens/cotaparlamentar1.png)
![Auditoria da Cota Parlamentar](imagens/cotaparlamentar2.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#2a78d6` azul | valor em risco, barra em destaque |
| `#b8c2cc` cinza | contexto e comparação |
| `#1f3a5f` azul escuro | títulos e texto dos gráficos |
| `#7A2238` vinho sobre `#F7EDE5` creme | página AbraAqui.html |

- Formatos: `.sql` (PostgreSQL), `.py`, `compose.yml`, `.sh` e `.ps1`, `.png`, `.html`.
- Números: 674.753 despesas de 2023 a 2025, 9 regras com peso, 53 mil despesas na fila de revisão.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
