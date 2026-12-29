# Para onde foi a emenda

O caminho do dinheiro das emendas parlamentares, da reserva no orçamento até quem recebeu. Refeito em PostgreSQL com 944 mil registros do Portal da Transparência. Até 2024, metade do dinheiro aparecia em nome de um banco; hoje, 75% aparece indo para prefeituras.

**Ferramentas:** SQL (PostgreSQL), Python, DuckDB

## O problema

O Portal da Transparência publica cada emenda e cada pagamento. Somar os arquivos sem olhar quem é o favorecido leva a uma conclusão errada: a de que metade do dinheiro foi para Brasília.

## Como foi feito

- **Baixar e anonimizar**: Dois arquivos do Portal, com 95 mil e 849 mil linhas. Cada emenda vira um número.
- **Classificar mais de 50 naturezas jurídicas**: Expressões regulares levam cada favorecido a um de seis destinos. Banco é tratado à parte.
- **Seguir o dinheiro**: Reservado, pago no ano, pago depois, cancelado e pendente, com a conta fechando.
- **Comparar por morador**: População de 2026 do IBGE. Dois municípios do RN ainda aparecem com o nome antigo e foram ligados ao atual.
- **Conciliar os arquivos**: O que uma emenda pagou tem de ser o que os favorecidos receberam.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Pago em 2025 contra a imprensa | R$ 31,5 bilhões, igual ao [divulgado](https://www.cnnbrasil.com.br/politica/governo-encerra-2025-com-pagamento-recorde-de-r-315-bilhoes-em-emendas/) |
| Resumo da emenda contra favorecidos | diferença de 0,1% a 8,0% por ano; 92% das emendas batem até R$ 1 |
| Pendente calculado contra o inscrito para o ano seguinte | R$ 8,39 bilhões em 2025 nas duas contas |
| Destinos refeitos em DuckDB | iguais aos do PostgreSQL |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para rodar, com um PostgreSQL ligado, na pasta paraondefoiaemenda: `pip install -r requirements.txt` e `python carregar.py`.

## Imagens

![Para onde foi a emenda](imagens/emenda1.png)
![Para onde foi a emenda](imagens/emenda2.png)
![Para onde foi a emenda](imagens/emenda3.png)
![Para onde foi a emenda](imagens/emenda4.png)
![Para onde foi a emenda](imagens/emenda5.png)
![Para onde foi a emenda](imagens/emenda6.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.sql`, `.py`, `.csv`, `.csv.gz`, `.json`, `.html`, `compose.yml`.
- Números: 944 mil registros, emendas de 2016 a 2026, 27 estados, 167 municípios do RN.
- Nomes de autores, pessoas e empresas foram retirados antes da carga.
- O programa recria os esquemas `chegada` e `emenda` do banco escolhido.
- Limites: chegar à prefeitura não mostra em que o dinheiro foi gasto. Dezembro de 2026 está incompleto.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
