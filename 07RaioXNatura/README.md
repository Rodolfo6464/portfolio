# Raio-X financeiro da Natura

Análise de crédito da Natura com as demonstrações públicas da CVM (DFP 2021–2025) e projeção de 2026 a 2028 em três cenários. No cenário base, a dívida líquida/EBITDA fica em no máximo 1,4x e a cobertura de juros em no mínimo 4,0x: a recomendação é manter o limite, com revisão semestral.

**Ferramentas:** Excel, Power Query

## O problema

Um credor precisa decidir se mantém o limite de crédito da Natura depois de anos de fluxo de caixa livre negativo e da incorporação da holding em 2025. Montei um modelo que lê os dados oficiais, projeta o balanço e mostra até onde a operação pode piorar antes de romper a política de crédito.

## Como foi feito

- **Power Query lendo a CVM**: A consulta abre os zips da DFP direto da pasta dados/cvm, extrai BPA, BPP, DRE e DFC consolidados da Natura &Co Holding e da Natura Cosméticos e mantém a apresentação mais recente de cada exercício.
- **Série contínua**: Holding até 2024 e Natura Cosméticos a partir de 2025, por causa da incorporação em 01/07/2025. O mapeamento de contas fica na aba Config.
- **Projeção com três cenários**: Base, otimista e pessimista, escolhidos por lista na aba Premissas. O balanço projetado fecha por construção nos três.
- **Sensibilidade e ponto de ruptura**: Tabelas de margem EBITDA x prazo de estoque e o cálculo exato da folga: a margem pode cair 2,6 p.p. e o prazo de estoque pode subir 85 dias em 2026.
- **Conciliação**: Consistência interna dos dados com diferença zero e confronto com os números publicados pela companhia, com cada diferença explicada.

## Como abrir

Baixe RaioXNatura.xlsx e abra no Excel. A aba Resumo tem a resposta; troque o cenário em Premissas. Para atualizar os dados, mantenha a pasta dados/cvm ao lado da planilha e use Dados > Atualizar tudo. Os PDFs dos três cenários estão em imagens/pdf.

## Imagens

![Raio-X financeiro da Natura](imagens/natura1.png)
![Raio-X financeiro da Natura](imagens/natura2.png)
![Raio-X financeiro da Natura](imagens/natura3.png)

## Cores, formatos e números

| Cor | Uso |
|---|---|
| fonte azul `#0000FF` em fundo amarelo `#FFF2CC` | célula de entrada, pode editar |
| fonte preta | fórmula, não editar |
| fonte verde `#008000` | valor puxado de outra aba |
| `#1F3864` com texto branco | cabeçalho e linha de dívida líquida |
| `#D9E1F2` | rótulos e blocos de cálculo |
| `#8EA9DB` | barras de fluxo de caixa livre |
| vermelho | dívida líquida/EBITDA acima do teto da política |

| Formato | Exemplo |
|---|---|
| R$ milhões `#,##0` | 21.823 |
| Negativo entre parênteses | (697) |
| Múltiplo `0,00x` | 1,84x |
| Percentual `0,0%` | 10,2% |
| Variação de percentual | +2,4 p.p. |
| Zero | aparece como - |

- Formatos: `.xlsx`, `.pq` (Power Query), `.zip` da CVM, `.pdf`, `.png`.
- Números: receita líquida de R$ 21.823 mi em 2025 (−9,4%); margem EBITDA de 7,8% para 10,2%; dívida líquida/EBITDA de 1,84x; fluxo de caixa livre de R$ 1.262 mi em 2028P.
- Os zips da CVM mantêm o nome oficial (dfp_cia_aberta_AAAA.zip), que a consulta usa para achar os arquivos.
- Premissas são hipóteses do exercício, não projeções da companhia. Não é recomendação de investimento.

---

Projeto de Rodolfo Ribeiro · [portfólio](https://portfolio-rodolforibeiro.netlify.app/)
