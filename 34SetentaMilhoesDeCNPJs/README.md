# 70 milhões de empresas

Todo o cadastro de CNPJ do país processado em três camadas com PySpark: o que veio, o que passou nos testes e o que responde perguntas. Usa os arquivos públicos da Receita Federal de dezembro de 2026.

**Ferramentas:** PySpark, Python (pandas), DuckDB na conferência

## O problema

O cadastro completo de CNPJ tem 26 GB de texto e não abre no Excel. Este projeto lê tudo, testa linha por linha e chega a tabelas pequenas, como a de que comércio falta em cada cidade.

## Como foi feito

- **Bronze**: Lê o texto original, guarda só as colunas necessárias e confere a contagem de linhas.
- **Prata**: Seis regras. O que falha vai para a quarentena com o motivo.
- **Junção**: Liga estabelecimento, empresa e MEI, e para se alguma linha for criada ou perdida.
- **Ouro**: Tabelas pequenas, prontas para responder.
- **Comparação**: Cada cidade contra as 40 mais próximas em população, na mesma região.

## Como conferi os números

| Conferência | Resultado |
|---|---|
| Contagem de cada arquivo | linhas do texto iguais às da camada bronze, nos 21 arquivos |
| Refeito com DuckDB, a partir de outra leitura | mesmos números nas 5.572 cidades e 12 tipos de comércio, e em todos os anos desde 2010 |
| Única diferença | 7 estabelecimentos ativos, dos registros partidos, que aqui vão para a quarentena |
| Dígito do CNPJ | conferido em todas as linhas, com a regra nova, que aceita letras |
| Defeitos plantados | arquivos inventados com 13 linhas ruins de 6 tipos: todas pegas, com o motivo certo |

## Como abrir

AbraAqui.html mostra os resultados no navegador. Para ver o código funcionar em um minuto, na pasta setentamilhoesdecnpjs, com Java 17: `pip install -r requirements.txt`, `python miniatura.py mini` e `python rodar.py mini lago saidamini`.

## Imagens

![70 milhões de empresas](imagens/cnpj1.png)
![70 milhões de empresas](imagens/cnpj2.png)
![70 milhões de empresas](imagens/cnpj3.png)
![70 milhões de empresas](imagens/cnpj4.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| `#7A1F2B` vinho | o destaque de cada gráfico |
| `#C98A93` rosa e `#B8C2CC` cinza | comparação |
| `#FBF6F1` creme | fundo da página AbraAqui.html |

- Formatos: `.py`, `.csv`, `.csv.gz`, `.html`.
- Números: 198 milhões de linhas, 21 arquivos, 6 regras, 5.571 cidades, 12 tipos de comércio, 40 minutos em 2 núcleos.
- Os arquivos da Receita não vêm no zip. `miniatura.py` cria arquivos inventados no mesmo formato.
- Limites: vale a atividade principal e o CNPJ registrado. Falta de comércio é pista, não prova.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
