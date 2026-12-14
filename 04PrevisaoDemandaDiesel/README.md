# Previsão de demanda de diesel no RN

Previsão das vendas de diesel no RN para out–dez/2026 (147,1 mil m³) com dados públicos da ANP de 1990 a 2026. O ETS erra 7,1% ao mês, ganha da regra "igual ao ano passado" e reduz o estoque de segurança em cerca de 21%.

**Ferramentas:** Python

## O problema

Quem revende diesel precisa saber quanto vai vender nos próximos meses. Errar para cima prende caixa em estoque; errar para baixo deixa a bomba vazia. Fiz a previsão de out–dez/2026 para o RN com dados públicos da ANP.

## Como foi feito

- **ETS e SARIMA**: ETS com tendência amortecida e SARIMA(0,1,1)(0,1,1)12, comparados com duas referências: igual ao ano passado e média de 3 meses. Se o modelo não ganha da regra simples, ele não vale a complexidade.
- **Teste no passado sem vazamento**: 92 origens móveis de jan/2019 a ago/2026, sempre prevendo 3 meses à frente só com os dados que existiam naquela data.
- **WAPE como métrica principal**: WAPE pesa o erro pelo volume e é fácil de explicar: o ETS erra 7,1% ao mês, contra 7,4% do SARIMA e 7,9% da regra do ano passado. Também medi MAE, viés e a cobertura real dos intervalos.
- **Do erro ao estoque**: Com o erro menor, o estoque de segurança cai cerca de 21%. 17 testes em pytest conferem os dados com a ANP e rodam o notebook inteiro do zero.

## Como abrir

Abra AbraAqui.html no navegador. A análise completa está em previsaodemandadiesel/AnaliseCompleta.html. Para rodar: instale previsaodemandadiesel/requirements.txt e abra o notebook previsaodieselrn.ipynb.

## Imagens

![Previsão de demanda de diesel no RN](imagens/diesel1.png)
![Previsão de demanda de diesel no RN](imagens/diesel2.png)
![Previsão de demanda de diesel no RN](imagens/diesel3.png)
![Previsão de demanda de diesel no RN](imagens/diesel4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#2a78d6` azul | ETS (modelo escolhido) |
| `#eb6834` laranja | regra igual ao ano passado |
| `#6b8e23` verde | SARIMA |
| `#8a94a3` cinza | média de 3 meses |
| `#1f3a5f` azul escuro | valor real |

- Formatos: `.ipynb`, `.py`, `.csv` (ANP), `.png`, `.html`.
- Números: previsão de 147,1 mil m³ para out–dez/2026; WAPE de 7,1% (ETS), 7,4% (SARIMA) e 7,9% (ano passado); 92 origens de teste; estoque de segurança cerca de 21% menor; 17 testes.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
