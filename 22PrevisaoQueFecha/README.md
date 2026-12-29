# Previsão que fecha a conta

Previsão de mortos e feridos graves nas rodovias federais para cada estado, cada região e o país, em que a soma das partes é sempre igual ao todo. Nos estados, o erro cai de 16,4% para 12,6%; no total do país, o modelo empata com repetir o ano anterior.

**Ferramentas:** Python, StatsForecast, HierarchicalForecast, pandas

## O problema

Quando cada área faz a própria previsão, a soma das partes não bate com o total. Aqui 33 séries são previstas e ajustadas para que estados, regiões e país contem a mesma história.

## Como foi feito

- **Montar a hierarquia**: Um país, cinco regiões e 27 estados, mês a mês desde janeiro de 2007.
- **Prever cada série**: Suavização exponencial, ARIMA e Theta, a média dos três e a regra simples, com a biblioteca StatsForecast.
- **Fazer a soma fechar**: Quatro formas de ajuste, do somar os estados à combinação ótima (MinTrace).
- **Escolher sem olhar o teste**: O método sai de dois períodos de 12 meses; os dois seguintes ficam só para medir.
- **Prever 12 meses**: Com o método escolhido e todos os dados até novembro de 2026.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Vítimas de 2025 contra o projeto 16 | 26.061 nas duas contas |
| Soma dos estados, regiões e país | igual em todos os meses, métodos e ajustes |
| Ajuste refeito com álgebra de matrizes | igual ao da biblioteca |
| Previsão sem ver o futuro | um teste multiplica por cinco os dados posteriores ao corte e nada muda |

## Como abrir

AbraAqui.html mostra a previsão no navegador. Para rodar, na pasta previsaoquefecha: `pip install -r requirements.txt` e `python previsao.py` (cerca de cinco minutos).

## Imagens

![Previsão que fecha a conta](imagens/previsao1.png)
![Previsão que fecha a conta](imagens/previsao2.png)
![Previsão que fecha a conta](imagens/previsao3.png)
![Previsão que fecha a conta](imagens/previsao4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.py`, `.csv`, `.html`.
- Números: 33 séries, 239 meses, 5 modelos, 4 formas de ajuste, 24 meses de teste.
- Limites: o modelo só conhece o passado. São dois períodos para escolher o método e dois para testar.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
