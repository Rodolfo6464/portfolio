"""Monta a página AbraAqui.html com os valores calculados na planilha."""
import json
from pathlib import Path

from openpyxl import load_workbook

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "#7A1F2B", "#C98A93", "#B8C2CC"


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def dados():
    w = load_workbook(AQUI / "CincoEmpresas.xlsx", data_only=True)
    p, c, v, d = w["Painel"], w["Conciliacao"], w["Prova"], w["Demonstracoes"]
    kp = [[p.cell(n, k).value for k in range(1, 6)] for n in range(9, 13)]
    rec, luc, ati, pat = kp
    emp = [(p.cell(15, k).value, p.cell(16, k).value, p.cell(17, k).value, p.cell(18, k).value) for k in range(2, 7)]
    dif = [[c.cell(n, k).value for k in range(1, 8)] for n in range(5, 17)]
    achadas = [x for x in dif if abs(x[3]) >= 1]
    mi = lambda x: br(x / 1e6)
    prova = [["Lucro nos livros da holding", v["B16"].value], ["Ajustes dos erros encontrados", v["B17"].value], ["Lucro parado no estoque do grupo", v["B18"].value], ["Lucro consolidado, parte da holding", v["B20"].value]]
    g = [
        {"tipo": "barras", "titulo": f"Somar as cinco empresas dobraria o lucro: R$ {mi(luc[1])} milhões em vez de R$ {mi(luc[2])}",
         "sub": "Soma simples das empresas e valor consolidado em 2025, em R$ milhões.", "legenda": [["soma das empresas", CINZA], ["consolidado", VINHO]],
         "linhas": [{"rotulo": k[0], "valor": mi(k[2]), "barras": [{"v": k[1], "cor": CINZA}, {"v": k[2], "cor": VINHO}], "dica": f"<b>{k[0]}</b>soma: R$ {mi(k[1])} mi<br>consolidado: R$ {mi(k[2])} mi<br>inflado em {br(100 * k[4], 0)}%"} for k in kp]},
        {"tipo": "barras", "titulo": f"Alimentos fatura {br(100 * emp[1][3], 0)}% para dentro do próprio grupo", "sub": "Parte da receita de cada empresa que vem de outra empresa do grupo.", "max": 0.3,
         "linhas": [{"rotulo": n, "valor": br(100 * q, 0) + "%", "v": q, "cor": VINHO if i == 1 else CINZA, "dica": f"<b>{n}</b>receita: R$ {mi(r)} mi<br>dentro do grupo: {br(100 * q)}%<br>lucro: R$ {mi(l)} mi"} for i, (n, r, l, q) in enumerate(emp) if r]},
        {"tipo": "tabela", "titulo": f"A conciliação achou {len(achadas)} diferenças, todas causadas por dois erros plantados", "sub": "O que uma empresa registra contra o que a outra registra, em R$.",
         "cab": ["Par", "Uma registra", "A outra registra", "Diferença"], "linhas": [[x[0], br(x[1], 0), br(x[2], 0), br(x[3], 0)] for x in achadas]},
        {"tipo": "tabela", "titulo": "O lucro da holding chega ao consolidado sem sobrar um real", "sub": "A holding reconhece as controladas por equivalência. Por isso os dois números têm de se encontrar. Em R$.",
         "cab": ["Passo", "Valor"], "linhas": [[a, br(b, 0)] for a, b in prova]},
    ]
    return {
        "titulo": "Cinco empresas, um balanço",
        "resumo": "Consolidação em Excel de um grupo fictício com cinco empresas, uma delas em dólar e duas com sócios minoritários. Escolhe-se o mês e o balanço do grupo se monta por fórmulas.",
        "kpis": [["R$ " + mi(luc[2]) + " mi", "de lucro do grupo em 2025, contra " + mi(luc[1]) + " na soma simples"], [br(100 * rec[4], 0) + "%", "é quanto a receita ficaria inflada pelas vendas internas"],
                 [f"{len(achadas)} de {len(dif)}", "pares de contas com diferença, explicados por dois erros"], ["R$ 0", "de diferença na prova do lucro e do patrimônio"]],
        "graficos": g,
        "perguntas": [
            ["Por que não basta somar?", "Porque a venda de uma empresa para outra do mesmo grupo não é venda do grupo. O mesmo vale para empréstimos, dividendos e para o lucro das controladas, que já aparece nos livros da holding."],
            ["O que é o lucro parado no estoque?", "Alimentos vende ao Varejo com margem de 25%. Enquanto a mercadoria não sai para o cliente final, esse lucro não existe para o grupo e é retirado."],
            ["Quais erros foram plantados?", "Uma nota de frete de R$ 380.000, emitida em 30/12, que Alimentos não lançou, e R$ 6.600 de juros que o Varejo lançou a menos. Cada um aparece no saldo e no resultado, daí as quatro diferenças."],
            ["Como a empresa americana entra?", "Ativos e passivos pelo dólar do fim do mês, resultado pela média de cada mês e patrimônio pelo dólar histórico. A diferença vai para o ajuste de conversão, conferido por dois caminhos. O câmbio é o real, do Banco Central."],
            ["O grupo existe?", "Não. Empresas, valores e erros são fictícios, gerados por um programa com semente fixa. A técnica segue a lógica das normas de consolidação e de conversão (CPC 36 e CPC 02)."],
            ["O que ficou de fora?", "Imposto diferido sobre o lucro no estoque, fluxo de caixa consolidado, perda de valor do ágio e mudança de participação durante o ano."]],
        "passos": [
            ["Gerar a base", "Lançamentos de 12 meses em partidas dobradas: todo débito tem seu crédito, e cada saldo entre empresas tem a contraparte identificada."],
            ["Conciliar", "Doze pares de contas comparados. O que não bate aparece em destaque e vira um ajuste documentado."],
            ["Eliminar", "Quatro grupos de eliminação em colunas separadas: saldos, receitas e custos internos, lucro no estoque e investimento. Cada coluna soma zero."],
            ["Converter e separar os minoritários", "Dólar em três critérios e parte dos sócios da Logística (20%) e do Varejo (40%)."],
            ["Provar", "O lucro e o patrimônio da holding são levados, passo a passo, até o consolidado."]],
        "conferencia": [
            ["Consolidação refeita em Python, sem ler as fórmulas", "igual em dezembro e em outros cinco meses, com diferença menor que R$ 1"],
            ["Conferências dentro da planilha", f"nove testes, situação: {p['B22'].value}"], ["Meses sem erro plantado", "a conciliação não acusa nada de janeiro a novembro"], ["Erros de fórmula", "nenhum em 1.200 fórmulas"]],
        "arquivos": [["CincoEmpresas.xlsx", "A consolidação, com o mês na célula amarela", "Excel"], ["gerarbase.py", "Gera os lançamentos fictícios", "Python"], ["montarplanilha.py", "Código que monta a planilha", "Python"], ["conferir.py", "Segundo cálculo, independente", "Python"], ["dados/", "Lançamentos, estoque e câmbio", "Excel"], ["tests/", "Seis testes", "pytest"]],
        "rodar": "Abra <code>CincoEmpresas.xlsx</code> e troque o mês na aba Painel. Para conferir: <code>pip install -r requirements.txt</code> e <code>python -m pytest -q</code>. Se rodar <code>montarplanilha.py</code>, abra e salve o arquivo no Excel antes dos testes, para as fórmulas serem calculadas.",
        "fonte": 'Dados fictícios. Câmbio: Banco Central, <a href="https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json&dataInicial=01/12/2024&dataFinal=31/12/2025">dólar PTAX de venda</a>.',
    }


def montar(s):
    html = (AQUI / "pagina.html").read_text(encoding="utf-8")
    for chave, valor in (("{{TITULO}}", s["titulo"]), ("{{RESUMO}}", s["resumo"]), ("{{DADOS}}", json.dumps(s, ensure_ascii=False))):
        html = html.replace(chave, valor)
    return html


if __name__ == "__main__":
    (AQUI.parent / "AbraAqui.html").write_text(montar(dados()), encoding="utf-8")
