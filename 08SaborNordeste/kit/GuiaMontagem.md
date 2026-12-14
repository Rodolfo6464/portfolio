# Dashboard Sabor do Nordeste — Guia de Montagem (Futurista B&W)

Tela: 1280 x 720 (16:9). Todas as posições abaixo são X, Y, Largura, Altura em pixels
(no Power BI: Formatar visual > Geral > Propriedades > Tamanho e Posição).

## 1. Preparar
1. Power BI Desktop > Obter dados > Excel > `CaseSaborNordestePowerBI.xlsx`
   e marque fVendas, fMetas, dCliente, dProduto, dVendedor, dCalendario.
2. Exibição > Temas > Procurar temas > `temafuturistabw.json`.
3. Modelo: crie as relações (1:* , filtro único):
   - dCliente[ID_Cliente] → fVendas[ID_Cliente]
   - dProduto[ID_Produto] → fVendas[ID_Produto]
   - dVendedor[ID_Vendedor] → fVendas[ID_Vendedor] e → fMetas[ID_Vendedor]
   - dCalendario[Data] → fVendas[Data]
   - Na fMetas, adicione a coluna `Data = DATEVALUE(fMetas[Ano_Mes] & "-01")`
     e relacione dCalendario[Data] → fMetas[Data]
4. dCalendario: Marcar como tabela de datas. Ordenar coluna `Mes` por `Mes_Num`.
5. Crie a tabela vazia `_Medidas` (Inserir dados > OK) e cole as medidas da seção 6.

## 2. Fundo e botões (repetir em cada página)
1. Crie 4 páginas: Executivo, Produtos, Clientes, Vendedores.
2. Página > Formatar > Plano de fundo da tela > Imagem = `fundo0X....png`,
   Ajuste da imagem = **Ajustar**, Transparência = 0%.
3. Página > Formatar > Plano de fundo da tela de papel de parede = #000000.
4. Botões de navegação: Inserir > Botões > **Em branco**, um sobre cada bloco da barra lateral:
   | Botão | X | Y | L | A | Ação > Tipo | Destino |
   |---|---|---|---|---|---|---|
   | 01 | 10 | 110 | 76 | 80 | Navegação de página | Executivo |
   | 02 | 10 | 206 | 76 | 80 | Navegação de página | Produtos |
   | 03 | 10 | 302 | 76 | 80 | Navegação de página | Clientes |
   | 04 | 10 | 398 | 76 | 80 | Navegação de página | Vendedores |
   - Estilo > Estado **Padrão**: preenchimento desligado, borda desligada (o fundo já desenha o botão).
   - Estado **Ao passar o mouse**: preenchimento #FFFFFF, transparência 85% (brilho sutil).
   - Estado **Pressionado**: preenchimento #FFFFFF, transparência 60%.
   - Dica: crie os 4 na página 1, depois copie e cole nas outras páginas (mantém a posição).
5. Botão extra de **Limpar filtros**: Inserir > Botões > Redefinir? Use Botão em branco,
   ação **Indicador** apontando para um indicador "Estado inicial" (Exibir > Indicadores,
   desmarque "Dados" não, mantenha marcado). Posição 10, 600, 76, 40, texto "RESET" branco 8pt.
6. Segmentações (área FILTROS, canto superior direito): Ano (dCalendario[Ano]) e Região,
   estilo **Lista suspensa**, em 1048, 26, 108, 28 e 1160, 26, 108, 28.
   Sincronize em todas as páginas: Exibir > Sincronizar segmentações.

## 3. Página 01 — Visão Executiva
Cartões (linha superior, todas as páginas usam as mesmas posições):
X = 115 / 347 / 579 / 811 / 1043 · Y = 86 · L = 210 · A = 80
Use o visual **Cartão (novo)** com rótulo de categoria cinza e valor 24pt branco.

| Cartão | Medida |
|---|---|
| 1 | Faturamento |
| 2 | Lucro |
| 3 | Margem % |
| 4 | Cresc. YoY % |
| 5 | Ticket Médio |

| Visual | Pos (X,Y,L,A) | Campos |
|---|---|---|
| Gráfico de linhas | 115,190,690,250 | Eixo dCalendario[Mes]; Legenda dCalendario[Ano]; Valor Faturamento |
| Mapa preenchido ou Barras horizontais | 827,190,440,250 | dCliente[UF]; Faturamento |
| Gráfico de rosca | 115,464,550,244 | fVendas[Canal]; Faturamento (raio interno 75%) |
| Gráfico de colunas + linha | 687,464,580,244 | dCalendario[Ano_Mes]; colunas Faturamento; linha Margem % |

## 4. Página 02 — Produtos
Cartões: Faturamento, Lucro, Margem %, Qtd Vendida, Desconto Médio %.
| Visual | Pos | Campos |
|---|---|---|
| Matriz | 115,190,570,518 | Linhas dProduto[Categoria] > [Produto]; Faturamento, Lucro, Margem %. Formatação condicional: barras de dados brancas em Faturamento |
| Barras horizontais | 707,190,560,250 | dProduto[Produto]; Margem % (ordenado desc) |
| Dispersão | 707,464,560,244 | Detalhes dProduto[Produto]; X Qtd Vendida; Y Margem %; Tamanho Faturamento |

## 5. Página 03 — Clientes & Regiões
Cartões: Faturamento, Nº Clientes Ativos, Ticket Médio, % Devolução, % Cancelamento.
| Visual | Pos | Campos |
|---|---|---|
| Mapa (Azure/ Mapa) | 115,190,550,518 | Local dCliente[Cidade]; Tamanho Faturamento. Estilo do mapa: **Escuro**/Grayscale |
| Colunas empilhadas | 687,190,580,250 | dCliente[Regiao]; Legenda dCliente[Segmento]; Faturamento |
| Tabela Top 10 | 687,464,580,244 | dCliente[Cliente], [Cidade], Faturamento, Margem %. Filtro do visual: Top N = 10 por Faturamento |

## 6. Página 04 — Vendedores & Metas
Cartões: Faturamento, Meta, Atingimento Meta %, % Devolução, Desconto Médio %.
| Visual | Pos | Campos |
|---|---|---|
| Colunas agrupadas + linha | 115,190,1152,250 | dVendedor[Vendedor]; colunas Faturamento e Meta; linha Atingimento Meta % |
| Medidor (Gauge) | 115,464,570,244 | Valor Faturamento; Destino Meta. Cor preenchimento #FFFFFF, fundo #262626 |
| Matriz | 707,464,560,244 | Linhas dVendedor[Vendedor]; Colunas dCalendario[Trimestre]; Valores Atingimento Meta %. Ícones condicionais (▲ ≥100%, ▼ <100%) |

## 7. Medidas DAX (tabela _Medidas)
```DAX
Faturamento = CALCULATE ( SUM ( fVendas[Valor_Liquido] ), fVendas[Status] = "Entregue" )
Lucro = CALCULATE ( SUM ( fVendas[Lucro] ), fVendas[Status] = "Entregue" )
Margem % = DIVIDE ( [Lucro], [Faturamento] )
Qtd Vendida = CALCULATE ( SUM ( fVendas[Quantidade] ), fVendas[Status] = "Entregue" )
Nº Pedidos = DISTINCTCOUNT ( fVendas[ID_Venda] )
Ticket Médio = DIVIDE ( [Faturamento], CALCULATE ( [Nº Pedidos], fVendas[Status] = "Entregue" ) )
Nº Clientes Ativos = CALCULATE ( DISTINCTCOUNT ( fVendas[ID_Cliente] ), fVendas[Status] = "Entregue" )
Fat. Ano Anterior = CALCULATE ( [Faturamento], SAMEPERIODLASTYEAR ( dCalendario[Data] ) )
Cresc. YoY % = DIVIDE ( [Faturamento] - [Fat. Ano Anterior], [Fat. Ano Anterior] )
Desconto Médio % = AVERAGE ( fVendas[Desconto_Pct] )
% Devolução = DIVIDE ( CALCULATE ( COUNTROWS ( fVendas ), fVendas[Status] = "Devolvido" ), COUNTROWS ( fVendas ) )
% Cancelamento = DIVIDE ( CALCULATE ( COUNTROWS ( fVendas ), fVendas[Status] = "Cancelado" ), COUNTROWS ( fVendas ) )
Meta = SUM ( fMetas[Meta] )
Atingimento Meta % = DIVIDE ( [Faturamento], [Meta] )
Seta YoY = IF ( [Cresc. YoY %] >= 0, "▲ ", "▼ " ) & FORMAT ( [Cresc. YoY %], "0.0%" )
```
Formatos: Faturamento, Lucro, Ticket, Meta → Moeda R$ sem decimais (ou "R$ #,0,K" para milhares).
Percentuais → Porcentagem, 1 casa decimal.
Se seu Power BI está em português, troque as vírgulas entre argumentos por ponto e vírgula.

## 8. Toques finais futuristas
- Fonte: Segoe UI Light nos números, Segoe UI Semibold em CAIXA ALTA nos títulos (ex.: "FATURAMENTO // MENSAL").
- Linhas: espessura 2, sem marcadores; ative **Sombreamento da área** com 85% de transparência.
- Dicas de ferramentas (tooltips): fundo #0E0E0E, texto branco.
- Interações: Formatar > Editar interações, deixe os cartões apenas filtrados (não filtrando).
- Exibição > Tamanho da página = 16:9 e Exibição > Ajustar à página.
