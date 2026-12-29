# Folha das prefeituras

Painel em Power BI com o gasto com pessoal das prefeituras do Rio Grande do Norte de 2018 a 2026: quem passou do limite da lei, por que o número caiu e o que acontece se a folha subir. As prefeituras acima do limite caíram de 91 para 9 entre 2018 e 2025, porque a receita cresceu mais que a folha.

**Ferramentas:** Power BI (DAX, Power Query, PBIP), Python (Polars), API do Siconfi

## O problema

Quando o gasto com pessoal passa de 54% da receita, a prefeitura não pode dar aumento nem contratar. A notícia traz a lista do momento; este projeto mostra a história de cada uma e o que a fez entrar ou sair da lista.

## Como foi feito

- **Baixar os relatórios**: Anexo 1 do Relatório de Gestão Fiscal de 167 prefeituras, pela API do Tesouro Nacional.
- **Padronizar**: O nome das contas e a numeração mudaram entre os anos. O código interno da conta liga todos.
- **Separar erros de preenchimento**: Receita muito fora dos anos vizinhos ou gasto fora de 15% a 100% da receita.
- **Descontar a inflação**: Pessoal e receita em preços de novembro de 2026, pelo IPCA.
- **Montar o painel**: Quinze medidas em DAX, três páginas e uma simulação de reajuste.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Percentual informado contra o recalculado | igual em todos os relatórios, com diferença menor que 0,01 ponto |
| Lista de 2026 contra a imprensa | as mesmas 36 prefeituras nas três faixas e a mesma mediana do [levantamento do Agora RN](https://agorarn.com.br/politica/prefeituras-rn-acima-teto-gasto-pessoal/) |
| Limites calculados | 54%, 51,3% e 48,6%, iguais aos do relatório |
| Referências do painel | um teste confere se todo campo usado existe no modelo |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para o painel:

1. Extraia o projeto em `C:\ProjetosNovos`, para existir `C:\ProjetosNovos\26FolhaDasPrefeituras`. Não abra de dentro do zip.
2. Abra `folhadasprefeituras/painel/FolhaDasPrefeituras.pbip` no Power BI Desktop.
3. Clique em Atualizar.
4. Com o filtro Ano em 2026, os cartões devem mostrar os números de `saida/esperado.csv`.

Para outra pasta, mude o parâmetro Pasta em Transformar dados, Editar parâmetros, com a barra no final.

## Imagens

![Folha das prefeituras](imagens/folha1.png)
![Folha das prefeituras](imagens/folha2.png)
![Folha das prefeituras](imagens/folha3.png)
![Folha das prefeituras](imagens/folha4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.pbip`, `.tmdl`, `.json` (painel e IPCA), `.csv`, `.py`, `.html`.
- Números: 167 municípios, nove anos, 1.480 relatórios, 15 medidas DAX, 3 páginas.
- A simulação de reajuste é hipotética.
- Limites: os números são os declarados pelas prefeituras. Relatórios com erro evidente saíram, com a lista em `dados/suspeitos.csv`.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
