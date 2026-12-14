# Quanto custa um atraso de entrega

Base pública da Olist com cerca de 100 mil pedidos: a nota média cai de 4,29 no prazo para 1,72 com 15 dias ou mais de atraso. A rota SP>RJ concentra 17,6% dos atrasos e 3,3% dos vendedores somam metade dos pedidos atrasados.

**Ferramentas:** SQL, Python

## O problema

Atraso de entrega incomoda, mas quanto ele custa? Usei a base pública da Olist, com cerca de 100 mil pedidos, para medir o efeito na nota e na recompra e, principalmente, apontar onde agir primeiro.

## Como foi feito

- **SQL em SQLite**: Cinco scripts: índices, base do pedido, base do cliente, coortes e rotas. ROW_NUMBER escolhe o item principal e a última avaliação de cada pedido, LEAD encontra a próxima compra do cliente, FIRST_VALUE define a coorte e RANK com soma acumulada ordena rotas e vendedores.
- **O cliente certo**: Na Olist, o customer_id muda a cada pedido. Por isso a recompra é medida pelo customer_unique_id: sem esse cuidado, ninguém pareceria voltar.
- **Efeito ajustado**: Comparei pedidos parecidos (mesma UF, categoria, faixa de frete e valor) e rodei uma regressão linear com erros robustos. Mesmo assim, 8 dias ou mais de atraso tiram cerca de 2,5 pontos da nota. É associação: o próximo passo seria um teste A/B.
- **Recompra, RFM e cenários**: Recompra em 180 dias com teste de proporções (valor-p 0,06), coortes mensais e segmentação RFM. Os cenários de redução do atraso usam premissas hipotéticas e estão marcados assim.
- **16 testes**: Em pytest: as consultas rodam em um banco com casos conhecidos, as funções são conferidas e o notebook roda inteiro do zero.

## Como abrir

Abra AbraAqui.html no navegador. A análise completa está em custodoatraso/AnaliseCompleta.html. Para rodar: instale as dependências de custodoatraso/requirements.txt e abra o notebook custodoatraso.ipynb.

## Imagens

![Quanto custa um atraso de entrega](imagens/atraso1.png)
![Quanto custa um atraso de entrega](imagens/atraso2.png)
![Quanto custa um atraso de entrega](imagens/atraso3.png)
![Quanto custa um atraso de entrega](imagens/atraso4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#2a78d6` azul | no prazo e referência |
| `#eb6834` laranja | atraso e alerta (acima de 1,5x a média) |
| `#b8c2cc` cinza | contexto |
| `#1f3a5f` azul escuro | rótulos e linha real |
| `#b2182b` a `#2166ac` | escala divergente das notas e do RFM |

- Formatos: `.ipynb`, `.py`, `.sql` (SQLite), `.csv`, `.png`, `.html`.
- Números: nota 4,29 no prazo e 1,72 com 15+ dias de atraso; SP>RJ com 17,6% dos atrasos; 3,3% dos vendedores com metade dos atrasos; cerca de 2,5 pontos a menos com 8+ dias; valor-p 0,06; 16 testes.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
