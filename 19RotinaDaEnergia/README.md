# Rotina diária da energia

Todo dia, a rotina baixa os dados do operador do sistema elétrico, testa, separa o que veio errado e publica um boletim do Nordeste. Se algo falha, ela para e mantém o boletim anterior. Em 2026 ela barrou quatro dias com dado errado; em três deles, o vento do Nordeste quase sumiu do arquivo oficial.

**Ferramentas:** Python, Airflow, dbt, DuckDB, SQL

## O problema

Um painel diário é tão bom quanto o dado que chega de madrugada. Aqui o foco é a rotina: o que fazer quando o arquivo vem incompleto, corrigido, atrasado ou com um código escrito diferente, sem publicar um número errado.

## Como foi feito

- **Baixar**: Só baixa se o servidor disser que o arquivo mudou. O arquivo novo troca o antigo de uma vez, para ninguém ler pela metade.
- **Carregar**: DuckDB recebe apenas os dias novos ou corrigidos, dentro de uma transação.
- **Transformar e testar**: dbt com cinco modelos e 17 testes: horas repetidas, dias faltando, dado velho, soma das regiões e balanço de energia.
- **Publicar**: Só acontece se nenhum teste falhar.
- **Agendar**: Airflow com três novas tentativas, espera crescente e aviso de falha.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Boletim refeito direto do arquivo do ONS | vento do dia e média iguais, em teste automatizado |
| Dias barrados conferidos em outra base | o vento existiu: 316, 256 e 284 GWh, contra 11, 4 e 5 no arquivo |
| Falhas simuladas | dado repetido, corrigido, faltando, velho e com vento zerado: todas tratadas |
| Soma das quatro regiões contra o total do Brasil | consumo igual em todos os 725 dias |

## Como abrir

AbraAqui.html mostra o último boletim e o que foi barrado. Para rodar, na pasta rotinadaenergia: `pip install -r requirements.txt` e `python rodar.py`. O agendamento com Airflow precisa de Linux ou WSL.

## Imagens

![Rotina diária da energia](imagens/energia1.png)
![Rotina diária da energia](imagens/energia2.png)
![Rotina diária da energia](imagens/energia3.png)
![Rotina diária da energia](imagens/energia4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.py`, `.sql`, `.yml`, `.parquet`, `.csv`, `.json`, `.html`.
- Números: 87 mil registros horários de 725 dias, 5 modelos, 17 testes de dados e 9 testes de comportamento.
- O nome `dbt_project.yml` é exigido pelo dbt.
- Limites: o balanço do ONS sai com cerca de dois dias de atraso. A rotina está pronta para agendar, mas não está no ar.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
