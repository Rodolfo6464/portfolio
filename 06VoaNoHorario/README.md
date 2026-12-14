# Voa no horário?

Pontualidade dos voos domésticos no Brasil em 2026 com a base pública VRA da ANAC: 765 mil linhas tratadas em Python e um painel em Tableau com indicadores, mapa de rotas, ranking de companhias e de rotas e mapa de calor de atrasos.

**Ferramentas:** Tableau, Python

## O problema

Quis responder a pergunta que todo passageiro faz: qual companhia e qual rota atrasam mais? Usei a base pública VRA da ANAC de 2026.

## Como foi feito

- **Preparação em Python**: Consolidei os arquivos mensais da ANAC: 765.248 linhas lidas e 715.873 no final, depois de remover duplicadas, recortar o escopo e registrar atrasos inválidos em um log de qualidade.
- **Conciliação mês a mês**: Voos previstos, realizados, cancelados e atrasados conferidos mês a mês antes de chegar ao painel. Se o total não fecha, o painel não sobe.
- **Hyper API**: Gerei o extrato com a Hyper API do Tableau e montei a pasta .twbx por script, então o painel abre pronto, sem configurar fonte de dados.

## Como abrir

Baixe voanohorario/Voanohorario.twbx e abra no Tableau Public ou Tableau Desktop. AbraAqui.html mostra o resumo. Os scripts Python preparam a base da ANAC.

## Imagens

![Voa no horário?](imagens/voo1.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#1f3a5f` azul escuro | título do painel |
| `#666666` cinza | subtítulo e fonte dos dados |

- Formatos: `.twbx` (Tableau), `.py`, `.csv`, `.png`, `.html`.
- Números: 765.248 linhas lidas e 715.873 no final; voos domésticos de 2026; horário de Brasília.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
