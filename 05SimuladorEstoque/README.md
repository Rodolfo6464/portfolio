# Simulador de estoque parado

Quarzela Distribuidora (empresa fictícia): 300 SKUs de cosméticos com curva ABC-XYZ, cobertura e ponto de pedido. Mostra que 33% do estoque (R$ 168 mil) está parado e simula quanto caixa cada cobertura-alvo libera.

**Ferramentas:** Excel

## O problema

Estoque parado é dinheiro parado. A Quarzela, distribuidora fictícia de cosméticos, tinha 33% do estoque sem giro, R$ 168 mil. Montei um simulador para mostrar quanto caixa cada cobertura-alvo libera.

## Como foi feito

- **SOMARPRODUTO com nomes**: Os cálculos usam SOMARPRODUTO com intervalos nomeados, como estoque, demanda diária, estoque de segurança e custo. A fórmula fica legível e não quebra quando a base cresce.
- **Curva ABC-XYZ**: ABC pelo valor e XYZ pela variação da demanda, com cortes ajustáveis. Separa o que gira do que está parado e mostra onde dá para cortar sem risco.
- **Cenários de 15 a 120 dias**: Para cada cobertura-alvo, a tabela calcula caixa liberado, itens em excesso, itens com risco de ruptura e estoque após o ajuste. O gestor escolhe o cenário vendo o custo e o risco lado a lado.
- **Aba de qualidade**: Datas inválidas, linhas duplicadas, códigos fora do padrão e saldos negativos tratados e conferidos contra o painel.

## Como abrir

Baixe simuladorestoque/SimuladorEstoqueQuarzela.xlsx e abra no Excel. AbraAqui.html explica cada aba. Os scripts Python geram a base fictícia e montam a planilha.

## Cores, formatos e números

| Cor | Uso |
|---|---|
| fonte azul `#0000FF` em fundo amarelo | célula de entrada, pode editar |
| fonte preta | fórmula, não editar |
| fonte verde `#008000` | link para outra aba |
| `#1F3A5F` com texto branco | cabeçalho |
| `#EEF2F7` | cartões de indicador |
| `#2A78D6` barras / `#EB6834` linha | gráficos |

| Formato | Exemplo |
|---|---|
| Moeda `R$ #,##0` | R$ 168.000 |
| Percentual `0,0%` | 33,0% |
| Inteiro `#,##0` | 1.250 |
| Zero | aparece como - |
| Data | dd/mm/aaaa |

- Formatos: `.xlsx`, `.py`, `.csv`, `.html`.
- Números: 300 SKUs; 33% do estoque parado (R$ 168 mil); cenários de cobertura de 15 a 120 dias. Empresa e dados fictícios.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
