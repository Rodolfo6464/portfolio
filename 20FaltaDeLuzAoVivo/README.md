# Falta de luz ao vivo

Detector de apagão que processa os avisos minuto a minuto, com Spark Structured Streaming. Testado com o apagão nacional de 14 de outubro de 2025, reproduzido a partir dos registros da ANEEL. No replay, o alerta nacional sai dois minutos depois do início, sem nenhum alarme falso em dois anos de dados.

**Ferramentas:** Python, Spark Structured Streaming, DuckDB, SQL

## O problema

Em um apagão, os avisos chegam atrasados, fora de ordem e de vários estados. O detector precisa decidir com o que já chegou, sem confundir uma queda local com um apagão nacional.

## Como foi feito

- **Preparar**: 18,9 milhões de registros de 2024 e 2025, sem as linhas repetidas de 2025 e com todas as horas em Brasília.
- **Escolher os limites**: A regra foi escolhida para não dar alarme falso em 2024 e depois conferida em 2025.
- **Simular a chegada**: 7.486 avisos com atraso sorteado, fora de ordem, em arquivos de um minuto, das 23:50 às 02:00.
- **Processar em fluxo**: Spark Structured Streaming com janelas de 5 minutos, espera por atrasados e estado gravado em disco.
- **Medir a noite**: Com os dados completos: quantos sem luz a cada momento e quanto cada distribuidora levou para religar.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Fluxo no Spark contra cálculo em lote | mesmos consumidores e mesmos avisos em todas as janelas, quando nada é descartado |
| Tamanho e hora do apagão | 11% dos consumidores na base; o ONS informou [11% da demanda](https://agenciainfra.com/blog/apagao-em-14-de-outubro-afetou-11-da-demanda-de-energia-diz-ons/), com início às 0h31, o mesmo minuto da base |
| Fuso horário | seis distribuidoras de outros fusos caem no mesmo intervalo de três minutos depois da correção |
| Dois anos de janelas | um único alerta nacional, na hora do apagão real |

## Como abrir

AbraAqui.html mostra a noite do apagão no navegador. Para rodar o detector, instale o Java 17 e, na pasta faltadeluzaovivo: `pip install -r requirements.txt`, `python simular.py` e `python fluxo.py`.

## Imagens

![Falta de luz ao vivo](imagens/apagao1.png)
![Falta de luz ao vivo](imagens/apagao2.png)
![Falta de luz ao vivo](imagens/apagao3.png)
![Falta de luz ao vivo](imagens/apagao4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.py`, `.parquet`, `.csv`, `.html`.
- Números: 18,9 milhões de registros de dois anos, 39 distribuidoras, 7.486 avisos na noite do apagão, 35 distribuidoras em alerta.
- É um replay de dados históricos, não um serviço ao vivo. Os atrasos dos avisos são hipotéticos.
- Limites: há só um apagão nacional na base, então não dá para medir quantos seriam perdidos. Kafka não foi usado.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
