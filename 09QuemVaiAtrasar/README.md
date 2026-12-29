# Quem vai atrasar?

Modelo que estima, na hora da compra, o risco de atraso de um pedido da Olist. Nos quatro meses de teste, os 10% de pedidos com maior risco atrasaram 11,1%, 2,5 vezes a média de 4,4%, e concentraram 25% dos atrasos.

**Ferramentas:** Python, scikit-learn, LightGBM, SHAP, MLflow, FastAPI, Docker

## O problema

O projeto [02](../02CustoDoAtraso) mostrou que o atraso derruba a nota do cliente. Este projeto dá o passo seguinte: apontar, no momento da compra, quais pedidos merecem uma ação preventiva, como avisar o cliente ou priorizar o despacho, antes que o atraso aconteça.

## Como foi feito

- **Só o que se sabe na compra**: Prazo prometido, rota, frete, peso e o histórico do vendedor e da rota. O histórico conta só entregas concluídas antes de cada compra; um teste confere isso pedido a pedido.
- **Backtest mensal**: Em cada mês, o modelo treina só com pedidos já entregues antes dele, como aconteceria na prática. Fevereiro a abril de 2018 servem para escolher o modelo; maio a agosto ficam intocados para o teste.
- **Nove candidatos**: Regressão logística, quatro LightGBM e a média de cada LightGBM com a logística, todos registrados no MLflow. O LightGBM sozinho perdeu para a logística na validação: na crise de fevereiro e março o atraso passou de tudo o que o treino tinha visto, e árvores não extrapolam. A média dos dois venceu a validação e, no teste, empatou com a logística (PR AUC 0,103 contra 0,106).
- **Decisão por custo**: Com premissas hipotéticas (atraso custa R$ 50, a ação evita 30%), a ação nesses pedidos se paga se custar até R$ 1,66 por pedido, contra R$ 0,66 sem modelo. Esses números ordenam o mês inteiro; com o limite usado no dia a dia, o valor é R$ 1,43.
- **Limite móvel do alerta**: Um limite fixo falha, porque o risco da plataforma muda de um mês para outro: no teste, ele marcaria de 3% a 51% dos pedidos. O limite é recalculado todo dia com os pedidos dos 3 dias anteriores (janela escolhida na validação), sem usar o alvo, e a parte em alerta fica entre 9% e 12%. Os pedidos em alerta atrasaram 9,5%, 2,2 vezes a média.
- **Explicação**: Valores SHAP para cada previsão. O tempo de entrega recente da plataforma, o da rota e a folga do prazo prometido são o que mais pesa.
- **Simulador**: AbraAqui.html roda o mesmo modelo no navegador, com TreeSHAP em JavaScript: você monta um pedido e vê a probabilidade, o alerta e os fatores que mais pesam. Também responde às principais perguntas sobre o projeto.
- **API e testes**: FastAPI com /prever, que devolve a probabilidade, o alerta e os três motivos principais, /limite, que recalcula o limite do dia, e Dockerfile para subir a API. 21 testes em pytest: histórico sem vazamento, limite que só olha para trás, SHAP conferido contra a biblioteca shap, reprodutibilidade, API, notebook rodando do zero e o simulador da página igual ao Python.

## Como abrir

Baixe e abra AbraAqui.html no navegador: tem o simulador, as perguntas e os gráficos, sem instalar nada. Nos gráficos, passe o mouse para ver os números; o botão do fim leva direto ao WhatsApp. A análise completa está no notebook quemvaiatrasar/quemvaiatrasar.ipynb. Para rodar: instale quemvaiatrasar/requirements.txt e execute `python treinar.py` e `python gerarpagina.py` na pasta quemvaiatrasar; os dados vêm da pasta do projeto 02. Para a API: `uvicorn api:app` ou `docker compose up`, e abra localhost:8000/docs.

## Imagens

![Quem vai atrasar?](imagens/atrasar1.png)
![Quem vai atrasar?](imagens/atrasar2.png)
![Quem vai atrasar?](imagens/atrasar3.png)
![Quem vai atrasar?](imagens/atrasar4.png)
![Quem vai atrasar?](imagens/atrasar5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#2a78d6` azul | modelo escolhido, decil de maior risco, meses de teste |
| `#eb6834` laranja | média e sorteio de referência, meses de validação |
| `#b8c2cc` cinza | regressão logística, demais decis, meses só de treino |
| `#1f3a5f` azul escuro | títulos e eixos |
| `#7A1F2B` vinho, `#C98A93` rosa e `#B8C2CC` cinza sobre `#FBF6F1` creme | página AbraAqui.html, com gráficos que mostram os números ao passar o mouse |

- Formatos: `.html` (simulador), `.js`, `.py`, `.ipynb`, `.csv`, `.png`, `.joblib` (modelo), `.json` (metadados), `Dockerfile`, `compose.yml`.
- Números: 96.203 pedidos entregues de 2017 a 2018, 6,8% atrasados; teste com 25.352 pedidos de maio a agosto de 2018; ROC AUC de 0,72 no teste; os 10% de maior risco atrasam 11,1% (2,5x a média) e concentram 25% dos atrasos.
- Custos e eficácia da ação são premissas hipotéticas, ajustáveis em modelo.py. Só entram pedidos entregues.
- Limites: em agosto o modelo perdeu força (1,6x a média, contra cerca de 3x nos outros meses). No topo ele exagera a probabilidade (previu 15,4%, o real foi 11,1%): vale mais a ordem do que o número.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
