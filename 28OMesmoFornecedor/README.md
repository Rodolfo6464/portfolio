# O mesmo fornecedor com vários nomes

Duas bases do governo escrevem o nome da mesma empresa de jeitos diferentes. Este projeto liga uma à outra só por nome e cidade e usa o CNPJ, escondido do modelo, para medir o acerto. Procurar o nome igual acha 60% dos casos; com limpeza e semelhança de texto, 90%.

**Ferramentas:** Python (Splink, DuckDB, pandas)

## O problema

Juntar cadastros de sistemas diferentes é tarefa comum de analista, e quase nunca há uma chave confiável. Sem gabarito, ninguém sabe quanto erra. Aqui o gabarito existe e fica escondido até a hora de medir.

## Como foi feito

- **Juntar as bases**: 501 mil notas fiscais de agosto a outubro de 2026 e 849 mil pagamentos do Portal da Transparência.
- **Limpar os nomes**: Sobram 37.646 fornecedores nas notas e 38.885 no cadastro.
- **Comparar só o que faz sentido**: Três filtros mantêm 98,4% dos pares certos ao alcance.
- **Ligar de cinco jeitos**: Do nome igual ao modelo probabilístico treinado sem gabarito.
- **Medir com o CNPJ**: Ajuste em metade das empresas e teste na outra.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Placar refeito em Python puro | igual, a partir das ligações gravadas |
| O modelo não enxerga o gabarito | um teste embaralha o CNPJ e as ligações não mudam |
| Nome igual e cidade igual | 99,9% de acerto, como se espera |
| Dados sem CPF nem CNPJ | um teste varre os arquivos |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para rodar, na pasta mesmofornecedor: `pip install -r requirements.txt` e `python ligar.py` (menos de um minuto).

## Imagens

![O mesmo fornecedor com vários nomes](imagens/nomes1.png)
![O mesmo fornecedor com vários nomes](imagens/nomes2.png)
![O mesmo fornecedor com vários nomes](imagens/nomes3.png)
![O mesmo fornecedor com vários nomes](imagens/nomes4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.py`, `.csv`, `.html`.
- Números: 501 mil notas fiscais, 9.754 fornecedores nas duas bases, cinco métodos.
- Sem CPF, sem CNPJ e sem empresário individual nos arquivos.
- Limites: só nome e cidade disponíveis; três meses de notas.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
