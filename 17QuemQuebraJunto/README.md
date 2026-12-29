# Quem quebra junto

Fundos brasileiros investem uns nos outros em até 13 camadas. Este projeto monta essa rede com 129.977 ligações e mostra quem seria atingido se um fundo caísse. Só com as carteiras de junho, a rede previu a queda de 3.920 fundos em 26/10/2026 com erro mediano de 0,008 ponto.

**Ferramentas:** Python, Polars, NetworkX, SciPy, teoria dos grafos

## O problema

Um fundo pode depender de outro sem citar o nome dele, porque os dois se ligam por fundos no meio do caminho. Este projeto abre essas camadas, mede até onde uma perda chegaria e testa a conta em um dia real de queda da bolsa.

## Como foi feito

- **Ler as carteiras**: Nove arquivos da CVM por mês, com cerca de 1 milhão de posições. Dívidas do fundo entram com sinal negativo; sem isso, a carteira não fecha com o patrimônio.
- **Montar a rede**: 30.396 fundos e 129.977 ligações, com peso igual à parte do patrimônio investida.
- **Medir camadas**: Teoria dos grafos com NetworkX: pilhas de fundos e um único ciclo, em que dois fundos investem um no outro.
- **Simular a queda**: Matriz esparsa com SciPy: cerca de 600 fundos testados, um por vez, na rede inteira.
- **Testar com um dia real**: A previsão pela rede foi comparada com as cotas de julho e de 26/10/2026.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Soma das posições contra o patrimônio informado | diferença de até 1% em 98% dos fundos |
| Queda camada por camada contra sistema de equações | iguais, em teste automatizado |
| Queda prevista contra a real em 26/10/2026 | correlação de 0,993 e erro mediano de 0,008 ponto |
| Exemplo de três fundos feito à mão | igual ao do programa |

## Como abrir

Baixe e abra AbraAqui.html no navegador: tem o desenho da rede e os gráficos. Para rodar, na pasta quemquebrajunto: `pip install -r requirements.txt` e `python rede.py`; os dados limpos já vêm na pasta.

## Imagens

![Quem quebra junto](imagens/rede1.png)
![Quem quebra junto](imagens/rede2.png)
![Quem quebra junto](imagens/rede3.png)
![Quem quebra junto](imagens/rede4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.html`, `.py`, `.parquet`, `.csv`.
- Números: 30.396 fundos, 129.977 ligações, R$ 14,3 trilhões somados, dos quais R$ 5,7 trilhões contados duas vezes.
- O teste supõe a perda e mede alcance; não diz que algum fundo vai quebrar.
- Limites: foto de junho de 2026, sem resgates em massa nem venda forçada. R$ 0,5 trilhão está em fundos de fora da base e não pode ser aberto.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
