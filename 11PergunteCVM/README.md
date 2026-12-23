# Pergunte à CVM

Perguntas em português sobre os 3.549 relatórios dos auditores que 841 empresas abertas enviaram à CVM de 2021 a 2025, com resposta e fonte. Nas perguntas sobre empresas que ficaram fora do treino, o ranker põe o trecho certo em 1º lugar em 80% dos casos, contra 29% da busca BM25, e 89% das respostas finais estão certas.

**Ferramentas:** Python, scikit-learn, BM25, LSA, regressão logística, JavaScript

## O problema

Todo ano cada empresa aberta publica o relatório do auditor: quem auditou, se a opinião teve ressalva, quais foram os principais assuntos de auditoria e se há dúvida sobre a continuidade da empresa. A informação é pública, mas está em milhares de textos quase iguais. Este projeto responde perguntas sobre eles e mostra de onde veio cada resposta.

## Como foi feito

- **Corpus**: Relatórios do auditor das DFP de 2021 a 2025, a versão mais recente de cada empresa e ano, divididos em seções (opinião, base, continuidade, ênfase, principais assuntos e outros) e em 51.390 trechos de cerca de 110 palavras. O texto padrão de responsabilidades fica de fora, e o auditor vem da assinatura.
- **Perguntas de treino e de avaliação**: 2.500 perguntas de treino sobre 80% das empresas e 500 de avaliação sobre as outras 186, com outras formas de perguntar e de escrever o nome da empresa.
- **Modelos**: Classificador de intenção (auditor, opinião, principais assuntos, continuidade ou ênfase), com TF-IDF e regressão logística, que acerta 89%. A empresa é reconhecida pelo peso das palavras raras do nome. A busca BM25 e os vetores LSA de 96 dimensões medem a semelhança. Um ranker de regressão logística junta nove variáveis e ordena os trechos.
- **Avaliação**: Cinco métodos com as mesmas perguntas. BM25 acerta 29% em 1º lugar, LSA quase nada (os relatórios são parecidos demais), regras fixas 63% e o ranker 80%. O ranker aprendeu a pesar contra o LSA: trecho parecido com qualquer pergunta costuma ser texto padrão.
- **Resposta com fonte**: Uma abertura com o fato pedido e as duas frases do relatório mais ligadas à pergunta, sempre com empresa, ano e seção. O tipo de opinião é conferido com o informado pela própria CVM.
- **LLM opcional**: llm.py manda os trechos numerados para um LLM escrever a resposta com citações [n] e usa outro LLM como juiz. Precisa de chave de API e não foi executado aqui; está testado com um cliente simulado.
- **Página e testes**: AbraAqui.html roda o mesmo buscador no navegador, sobre 30 grandes empresas, e mostra cada etapa do modelo. 15 testes em pytest, incluindo um que confere 120 respostas da página contra o Python e o notebook rodando do zero.

## Como abrir

Baixe e abra AbraAqui.html no navegador: faça perguntas e veja a intenção, a empresa e o ranking de cada resposta, sem instalar nada. Nos gráficos, passe o mouse para ver os números; o botão do fim leva direto ao WhatsApp. A análise completa está no notebook perguntecvm/perguntecvm.ipynb. Para rodar: instale perguntecvm/requirements.txt e execute `python avaliar.py` e `python gerarpagina.py` na pasta perguntecvm; os dados vêm da pasta do projeto 07.

## Imagens

![Pergunte à CVM](imagens/cvm1.png)
![Pergunte à CVM](imagens/cvm2.png)
![Pergunte à CVM](imagens/cvm3.png)
![Pergunte à CVM](imagens/cvm4.png)
![Pergunte à CVM](imagens/cvm5.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#2a78d6` azul | ranker, peso positivo, último ano |
| `#1f3a5f` azul escuro | acerto entre os cinco primeiros, títulos |
| `#eb6834` laranja | peso negativo no ranker, EY |
| `#b8c2cc` cinza | métodos de comparação, anos anteriores, outras firmas |
| `#7A1F2B` vinho, `#C98A93` rosa e `#7C8B99` cinza azulado sobre `#FBF6F1` creme | página AbraAqui.html, com gráficos que mostram os números ao passar o mouse |

- Formatos: `.html` (página), `.js`, `.py`, `.ipynb`, `.csv`, `.json`, `.png`.
- Números: 3.549 relatórios de 841 empresas; ranker com 80% de acerto em 1º lugar e 90% entre os cinco primeiros; 89% de respostas certas; as quatro grandes firmas assinam 67% dos relatórios de 2025; 8,3% dos relatórios de 2025 apontam incerteza sobre a continuidade operacional.
- As perguntas de avaliação são geradas a partir de modelos de frase escritos à parte, sobre empresas que o modelo não viu. Não é recomendação de investimento.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
