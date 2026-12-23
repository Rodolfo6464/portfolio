# Por que o cliente reclama?

Deep learning e regras sobre 40.882 comentários de clientes da Olist. Das 10.886 reclamações (notas 1 e 2), 44% falam de atraso ou não entrega. Nesses pedidos, 55% dos entregues chegaram atrasados, contra 9,7% entre todos os pedidos entregues com comentário. Uma BiGRU com atenção aponta a nota baixa pelo texto com F1 de 0,836, só um pouco acima dos 0,828 da regressão logística.

**Ferramentas:** Python, PyTorch, scikit-learn, JavaScript

## O problema

Os projetos [02](../02CustoDoAtraso) e [09](../09QuemVaiAtrasar) mediram o atraso pelos números. Este lê o que o cliente escreveu, para saber do que ele reclama e quanto disso é entrega.

## Como foi feito

- **Divisão por data**: Treino até fevereiro de 2018, validação em março e abril, teste de maio em diante. 94% dos comentários do teste não aparecem no treino, e neles o resultado é o mesmo.
- **Nota baixa pelo texto**: Três modelos comparados. TF-IDF com regressão logística, média de embeddings (estilo fastText) e BiGRU com atenção em PyTorch, com parada antecipada e limite escolhidos na validação. A BiGRU ganha por pouco (ROC AUC 0,965 contra 0,964) e as duas discordam em só 3,5% dos comentários. O ganho da rede é mostrar, pela atenção, as palavras decisivas.
- **Motivos**: Não há rótulo de motivo na base. Regras de palavras-chave, escritas olhando só reclamações do período de treino, dão rótulos fracos, e um modelo aprende com eles. 300 reclamações do período de teste foram rotuladas uma a uma, com apoio de IA: 100 escolhem o método e 200 só medem. As regras com o modelo têm F1 de 0,80 (regras sozinhas 0,79, modelo sozinho 0,77).
- **Motivo x atraso**: Cada reclamação foi cruzada com o pedido. Nas queixas de entrega, 55% dos pedidos entregues atrasaram e 21% nem foram entregues. Nas de defeito, só 4% atrasaram.
- **Página e testes**: AbraAqui.html roda a BiGRU e os motivos no navegador, com os pesos exportados do PyTorch; um teste confere 300 comentários contra o Python. 15 testes em pytest, incluindo divisão por data, rótulos manuais, regras, reprodutibilidade da rede e o notebook rodando do zero.

## Como abrir

Baixe e abra AbraAqui.html no navegador: escreva um comentário e veja a chance de nota baixa, as palavras em que a rede prestou atenção e os motivos encontrados. Nos gráficos da página, passe o mouse para ver os números, e o botão do fim leva direto ao WhatsApp. A análise completa está no notebook porquereclama/porquereclama.ipynb. Para rodar: instale porquereclama/requirements.txt e execute `python treinar.py` e `python gerarpagina.py` na pasta porquereclama; os dados vêm da pasta do projeto 02.

## Imagens

![Por que o cliente reclama?](imagens/reclama1.png)
![Por que o cliente reclama?](imagens/reclama2.png)
![Por que o cliente reclama?](imagens/reclama3.png)
![Por que o cliente reclama?](imagens/reclama4.png)
![Por que o cliente reclama?](imagens/reclama5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#2a78d6` azul | motivo principal, BiGRU, regras com modelo, entregue com atraso |
| `#eb6834` laranja | não entregue, modelo sozinho, produto errado |
| `#1f3a5f` azul escuro | F1 da BiGRU, defeito, títulos |
| `#b8c2cc` cinza | outros modelos e motivos, regras sozinhas |
| `#7A1F2B` vinho, `#C98A93` rosa e `#B8C2CC` cinza sobre `#FBF6F1` creme | página AbraAqui.html, com gráficos que mostram os números ao passar o mouse |

- Formatos: `.html` (página), `.js`, `.py`, `.ipynb`, `.csv`, `.json`, `.png`.
- Números: 40.882 comentários, 10.886 reclamações; 44% por entrega, 26% por atendimento, troca ou reembolso, 14% produto errado, 13% defeito, 12% pedido incompleto e 21% sem motivo identificado (uma reclamação pode ter mais de um); BiGRU com F1 de 0,836 e ROC AUC de 0,965 no teste.
- Limites: os rótulos de motivo são fracos e os 300 manuais são poucos. A regra de produto errado também marca alguns pedidos incompletos ("comprei duas e chegou uma"), e as regras não pegam abreviações como "n foi entregue". O BERTimbau ficou de fora porque este ambiente não tem GPU nem acesso ao repositório de modelos.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
