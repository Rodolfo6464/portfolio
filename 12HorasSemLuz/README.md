# Horas sem luz

Refiz do zero, em SQL, o indicador oficial de falta de energia a partir de 18,9 milhões de registros da ANEEL. O cálculo bate com o oficial e mostra o que ele não conta. Em 2025 o indicador diz 9,2 horas por consumidor; somando emergências e dias críticos, foram 17,1.

**Ferramentas:** SQL (DuckDB), Python, Polars

## O problema

O DEC diz quantas horas cada consumidor ficou sem luz no ano, e a ANEEL divulga o resultado pronto. Este projeto parte dos registros de cada interrupção, refaz a conta, compara com o oficial e separa o que a regra deixa de fora.

## Como foi feito

- **Ler e desconfiar**: O primeiro SQL conta as cópias de cada linha antes de qualquer soma. Foi assim que a duplicação de 2025 apareceu.
- **Limpar**: Duração em horas, corte de 3 minutos, motivo agrupado e causa padronizada: a mesma causa vem escrita com ponto e vírgula, hífen ou barra, com e sem acento.
- **Refazer o indicador**: Consumidores vezes horas, por conjunto e mês, dividido pelos consumidores do conjunto.
- **Comparar com o oficial**: Diferença por conjunto e mês, lista das distribuidoras que divergem e dos meses que faltam no arquivo.
- **Analisar**: Funções de janela para posição, concentração e causas; limite da ANEEL por conjunto.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| DEC do Brasil em 2024 | 10,24 h na base, igual às [10,24 h divulgadas pela ANEEL](https://www.folhape.com.br/economia/consumidores-ficaram-em-media-1024-horas-sem-energia-no-ano-de/401915/); 10,19 h refeito |
| DEC do Brasil em 2025 | 9,30 h na base, igual às [9,3 h divulgadas pela ANEEL](https://mercadoeconsumo.com.br/15/04/2026/economia/consumidores-ficaram-93-horas-em-media-sem-energia-em-2025-diz-aneel/amp/); 9,23 h refeito |
| Diferença de 2025 sem os meses que faltam | 0,10% no total de 36.829 conjuntos e meses |
| Mesmo cálculo refeito em Polars | igual ao SQL na amostra do Rio Grande do Norte, em teste automatizado |

## Como abrir

Baixe e abra AbraAqui.html no navegador. Para rodar, na pasta horassemluz: `pip install -r requirements.txt` e `python rodar.py` (amostra do RN, em segundos). Para o Brasil inteiro: `python baixar.py` e `python rodar.py completo`.

## Imagens

![Horas sem luz](imagens/luz1.png)
![Horas sem luz](imagens/luz2.png)
![Horas sem luz](imagens/luz3.png)
![Horas sem luz](imagens/luz4.png)
![Horas sem luz](imagens/luz5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.html`, `.sql`, `.py`, `.parquet` (amostra), `.csv`.
- Números: 18,9 milhões de registros diferentes de 2024 e 2025, 52 distribuidoras, 3.093 conjuntos em 2025.
- Limites: nove meses de distribuidoras não têm registro no arquivo da ANEEL, o que subestima principalmente Copel e Enel RJ em 2025. O limite da ANEEL vale para o DEC; a comparação com o tempo total é só uma referência. Não entram as cooperativas.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
