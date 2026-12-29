# Raio X dos fundos

Painel em Power BI com 2.080 fundos ao alcance do público geral: quem ganhou do CDI, quanto a taxa pesa e para onde foi o dinheiro. Inclui os fundos que fecharam no caminho. No período inteiro, 35% ganharam do CDI, mas a resposta muda com a data final.

**Ferramentas:** Power BI (DAX, Power Query, PBIP), SQL (DuckDB), Python (Polars)

## O problema

Quem investe em fundo quer saber se valeu mais a pena do que deixar o dinheiro no CDI. A base da CVM responde, desde que se cuide de três coisas: fundos que fecharam somem do cadastro, a migração para a norma nova duplica linhas e a comparação tem de usar os mesmos dias para o fundo e para o CDI.

## Como foi feito

- **Ler 12,7 milhões de linhas**: Informe diário da CVM de 24 meses. No dia em que um fundo migra para a norma nova, ele aparece duas vezes; só um registro fica.
- **Montar a foto de 2024**: Público-alvo, categoria e taxa vêm do extrato mais recente até 31/12/2024. O cadastro atual não serve: quem fechou some dele.
- **Modelar em estrela**: Uma tabela de fundos, um calendário, o fator mensal de cada fundo e o do CDI.
- **Escrever as medidas**: Doze medidas em DAX. O retorno multiplica fatores mensais, então vale para qualquer período escolhido no filtro.
- **Conferir fora do Power BI**: Os mesmos números são calculados em Python, e a tabela para comparar vem na pasta saida.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Fundos de Tesouro Selic sem taxa | andam junto com o CDI, com menos de 0,6% de diferença em 23 meses |
| Patrimônio = anterior x cota + entradas e saídas | fecha em 99,8% dos dias |
| Retornos em dois caminhos | SQL sobre a base diária e Python sobre a tabela mensal dão 35,48% acima do CDI |
| Referências do painel | um teste confere se todo campo usado nos gráficos e nas medidas existe no modelo |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para o painel:

1. Extraia o projeto em `C:\ProjetosNovos`, para existir `C:\ProjetosNovos\13RaioXFundos`. Não abra de dentro do zip.
2. Abra `raioxfundos/painel/RaioXFundos.pbip` no Power BI Desktop.
3. Clique em Atualizar.
4. Sem filtro, os cartões devem mostrar os números de `saida/esperado.csv`.

Para outra pasta, mude o parâmetro Pasta em Transformar dados, Editar parâmetros, com a barra no final.

## Imagens

![Raio X dos fundos](imagens/fundos1.png)
![Raio X dos fundos](imagens/fundos2.png)
![Raio X dos fundos](imagens/fundos3.png)
![Raio X dos fundos](imagens/fundos4.png)
![Raio X dos fundos](imagens/fundos5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.pbip`, `.tmdl`, `.json` (painel), `.csv`, `.py`, `.html`.
- Números: 12,7 milhões de linhas lidas, 2.080 fundos, 174 encerrados no período, 23 meses, 12 medidas DAX, 3 páginas.
- Limites: fundos que investem em outros fundos contam duas vezes no patrimônio. Retorno antes do imposto de renda. 39 fundos divididos em subclasses ficaram de fora. Não é recomendação de investimento.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
