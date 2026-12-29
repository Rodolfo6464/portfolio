# O vento jogado fora

Quanto cada usina eólica do Rio Grande do Norte deixou de gerar por ordem do operador do sistema. Em 2026, até 27 de dezembro, foram 9,4 TWh: 26% do que o vento permitia. A perda vai de 5% a 52% conforme a usina, e quatro de cada dez MWh cortados vêm do limite das linhas que saem de uma única subestação.

**Ferramentas:** Python, Polars, DuckDB, LightGBM, Streamlit

## O problema

O Rio Grande do Norte é o estado com mais energia eólica cortada do país. O corte aparece nas notícias como um número só; aqui ele é aberto por usina, hora e motivo, e testo se dá para prever o do dia seguinte.

## Como foi feito

- **Juntar 63 meses**: Dados de meia em meia hora, de outubro de 2021 a dezembro de 2026: 4,9 milhões de linhas do RN, com Polars.
- **Medir a perda**: Energia cortada dividida pela soma do que foi gerado e do que foi cortado, por usina, mês e hora.
- **Achar o motivo**: O texto livre do operador, disponível desde setembro de 2025, foi agrupado pelas linhas citadas.
- **Prever o dia seguinte**: LightGBM com o histórico até a véspera, testado mês a mês em 2026 contra três regras simples.
- **Mostrar**: Painel em Streamlit, com escolha de ano e usina.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Corte por dois caminhos | o valor publicado pelo ONS e a conta refeita (referência final menos geração) em DuckDB dão o mesmo total em todos os anos |
| Soma das usinas, dos meses, das horas e dos motivos | todas iguais ao total do estado: 9,45 TWh em 2026 |
| Previsão sem ver o futuro | um teste altera os dados de um dia e confirma que nada muda nas variáveis daquele dia |
| Duplicidade | nenhuma usina repetida na mesma meia hora |

## Como abrir

Baixe e abra AbraAqui.html no navegador. Para o painel, na pasta ventojogadofora: `pip install -r requirements.txt` e `streamlit run app.py`; os dados resumidos já vêm na pasta.

## Imagens

![O vento jogado fora](imagens/vento1.png)
![O vento jogado fora](imagens/vento2.png)
![O vento jogado fora](imagens/vento3.png)
![O vento jogado fora](imagens/vento4.png)
![O vento jogado fora](imagens/vento5.png)
![O vento jogado fora](imagens/vento6.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.html`, `.ipynb`, `.py`, `.parquet`, `.csv`.
- Números: 4,9 milhões de medições de meia hora no RN, de outubro de 2021 a 27 de dezembro de 2026.
- O valor em reais usa o custo marginal de operação; não é a perda de receita das usinas.
- Limites: o corte é estimado pelo ONS e pode ser revisado. O modelo não tem previsão de vento nem de consumo e prevê menos corte do que o real.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
