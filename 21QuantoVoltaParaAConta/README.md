# Quanto volta para a conta

Quando falta luz além do limite, a distribuidora tem de devolver dinheiro na conta. Este projeto mede, em PostgreSQL, quanto volta, para quem e quanto dá por hora sem luz, de 2020 a 2026. Em 2025 voltaram R$ 1,02 bilhão, ou R$ 0,64 por hora sem luz.

**Ferramentas:** SQL (PostgreSQL), Python, DuckDB

## O problema

O projeto [12](../12HorasSemLuz) mede quanto tempo faltou luz. Este mostra o outro lado: quanto dinheiro voltou para quem ficou no escuro, e por que a mesma hora sem luz vale seis vezes mais em uma distribuidora do que em outra.

## Como foi feito

- **Carregar sem julgar**: 2,8 milhões de linhas entram como vieram, em uma área de chegada.
- **Medir e tirar a repetição**: O SQL conta as linhas repetidas antes de limpar. Nas poucas chaves com dois valores diferentes, fica o maior.
- **Traduzir as siglas**: PGUCMTNUDS vira valor pago, consumidor, média tensão, rural, emergência. Uma expressão regular separa as 96 siglas em colunas.
- **Modelar em estrela**: Chaves, restrições e índices no PostgreSQL. Se uma sigla nova não for entendida, a carga para.
- **Analisar**: Funções de janela, média móvel, participação acumulada, reincidência e uma função pronta para consultar qualquer distribuidora.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Total pago a consumidores em 2024 | R$ 1.120,1 milhões e 27,3 milhões de compensações; [divulgado](https://cenarioenergia.com.br/2026/04/15/qualidade-do-fornecimento-melhora-no-brasil-mas-compensacoes-ainda-superam-r-1-bilhao-aponta-aneel/): 1.122 e 27,3 |
| Total pago a consumidores em 2025 | R$ 1.005,4 milhões; divulgado: 1.002 |
| Mesmas somas em DuckDB | iguais nos sete anos |
| Horas sem luz contra o projeto 12 | cinco distribuidoras comparadas, diferença menor que 0,15 hora |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para rodar, com um PostgreSQL ligado, na pasta quantovoltaparaaconta: `pip install -r requirements.txt` e `python carregar.py`.

## Imagens

![Quanto volta para a conta](imagens/volta1.png)
![Quanto volta para a conta](imagens/volta2.png)
![Quanto volta para a conta](imagens/volta3.png)
![Quanto volta para a conta](imagens/volta4.png)
![Quanto volta para a conta](imagens/volta5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.sql`, `.py`, `.csv.gz`, `.csv`, `.html`, `compose.yml`.
- Números: 2,8 milhões de linhas, 96 siglas traduzidas, 7 anos, 3.119 conjuntos em 2025.
- O programa recria os esquemas `chegada` e `analise` do banco escolhido.
- Limites: 2026 está incompleto na base. A média por hora mistura quem recebeu e quem não recebeu.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
