# O alerta de dengue avisa antes?

Teste do InfoDengue, sistema da Fiocruz e da FGV, nos 167 municípios do Rio Grande do Norte. Quantos surtos ele avisou, com que antecedência e com quantos alarmes falsos. Em cidades com mais de 30 mil habitantes, o amarelo avisou 76% dos surtos; nas menores, 19%.

**Ferramentas:** R (data.table, testthat), Python na conferência

## O problema

Um sistema de alerta só ajuda se avisar antes e não gritar à toa. O InfoDengue publica um nível de alerta por município toda semana. Este projeto confere, surto a surto, se ele chegou antes.

## Como foi feito

- **Baixar o histórico**: 148 mil linhas da API: 167 municípios, 885 semanas, de 2010 a dezembro de 2026.
- **Descobrir o que o dado é**: A data da versão mostrou que o passado é recalculado. Isso mudou a pergunta do projeto.
- **Definir surto sem usar o alerta**: Só casos e população, para o sistema não ser juiz de si mesmo.
- **Medir dos dois lados**: Quantos surtos foram avisados e quantos alarmes estavam certos.
- **Comparar com regras simples**: Ajustadas até 2018 e medidas de 2019 em diante.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Placar refeito em Python | mesmos surtos, avisos e alarmes |
| Definição de surto de 100 a 500 casos por 100 mil | a diferença entre cidades maiores e menores se mantém |
| Corte de 20, 50 e 100 mil habitantes | a conclusão é a mesma |
| Incerteza | 2.000 sorteios de municípios inteiros |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para rodar, na pasta alertadedengue: `Rscript analise.R` e `Rscript gerarpagina.R`. Os dados já vêm na pasta.

## Imagens

![O alerta de dengue avisa antes?](imagens/dengue1.png)
![O alerta de dengue avisa antes?](imagens/dengue2.png)
![O alerta de dengue avisa antes?](imagens/dengue3.png)
![O alerta de dengue avisa antes?](imagens/dengue4.png)
![O alerta de dengue avisa antes?](imagens/dengue5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.R`, `.py`, `.csv`, `.csv.gz`, `.html`.
- Números: 148 mil linhas, 167 municípios, 885 semanas, 297 surtos de 2019 a 2026.
- A definição de surto e o corte de 30 mil habitantes são escolhas deste projeto, testadas com outros valores.
- Limites: o histórico público é recalculado depois, então não mostra o alerta que o gestor viu na semana.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
