"""Monta CincoEmpresas.xlsx: consolidação com fórmulas vivas a partir dos lançamentos."""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

import gerarbase as gb

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "7A1F2B", "F5E6DC", "B8C2CC"
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
EMP = list(gb.EMPRESAS)
N = '#,##0;(#,##0);-'
fino = Side(style="thin", color="E8DCD3")
wb = Workbook()
wb.remove(wb.active)


def fonte(**k):
    return Font(name="Arial", size=k.pop("size", 10), **k)


def aba(nome, larguras, titulo, sub):
    ws = wb.create_sheet(nome)
    ws.sheet_view.showGridLines = False
    for i, l in enumerate(larguras, 1):
        ws.column_dimensions[L(i)].width = l
    ws["A1"], ws["A2"] = titulo, sub
    ws["A1"].font, ws["A2"].font = fonte(size=16, bold=True, color=VINHO), fonte(color="6B5650")
    return ws


def cab(ws, linha, textos, col=1):
    for i, t in enumerate(textos):
        c = ws.cell(linha, col + i, t)
        c.font, c.fill = fonte(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=VINHO)
        c.alignment = Alignment(horizontal="left" if col + i == 1 else "center", vertical="center", wrap_text=True)


def por(ws, ref, valor, fmt=None, cor="000000", negrito=False, fundo=None):
    c = ws[ref]
    c.value, c.font, c.border = valor, fonte(color=cor, bold=negrito), Border(bottom=fino)
    if fmt:
        c.number_format = fmt
    if fundo:
        c.fill = PatternFill("solid", fgColor=fundo)
    return c


def nome(n, ref):
    wb.defined_names[n] = DefinedName(n, attr_text=ref)


painel = aba("Painel", [50, 18, 18, 18, 18, 18, 18], "Grupo Aroeira: cinco empresas, um balanço", "Grupo fictício. Escolha o mês na célula amarela: tudo mostra o acumulado de 2025 até ele. Valores em R$.")
cons = aba("Consolidacao", [34] + [15] * 5 + [15, 14, 14, 14, 14, 14, 14, 16], "Papel de trabalho da consolidação", "Débito positivo, crédito entre parênteses. Cada coluna de eliminação soma zero.")
demo = aba("Demonstracoes", [46, 20, 14, 5, 46, 20], "Demonstrações consolidadas", "Resultado acumulado no ano e balanço no mês escolhido.")
conc = aba("Conciliacao", [44, 17, 17, 17, 17, 20, 34], "Conciliação entre empresas do grupo", "O que uma empresa diz que tem a receber da outra contra o que a outra diz que deve.")
ajus = aba("Ajustes", [9, 7, 9, 36, 17, 70], "Ajustes de consolidação", "Lançamentos feitos só na consolidação, para corrigir o que a conciliação apontou. Azul: digitado.")
conv = aba("Conversao", [46, 18, 14, 18], "Empresa americana em reais", "Ativos e passivos pelo câmbio de fechamento, resultado pela média de cada mês, patrimônio pelo câmbio histórico.")
prov = aba("Prova", [66, 18, 18, 18, 18, 18], "Prova da consolidação", "O consolidado tem de levar ao lucro e ao patrimônio da holding, que já reconhece as controladas por equivalência.")
camb = aba("Cambio", [14, 14, 14], "Dólar", "Banco Central, PTAX venda. Mês 0 é dezembro de 2024.")
cont = aba("Contas", [9, 36, 14, 12], "Plano de contas e empresas", "Parte da holding em cada empresa.")
esto = aba("EstoqueGrupo", [10, 8, 22, 18], "Estoque comprado de Alimentos ainda não vendido", "A margem de Alimentos nesse estoque é lucro que o grupo ainda não realizou.")
lanc = aba("Lancamentos", [10, 7, 9, 13, 17, 17, 50], "Lançamentos de 2025", "Dados fictícios. A empresa USA lança em dólar. A coluna F converte o resultado pela média do mês.")

# ---- dados
cab(camb, 4, ["Mês", "Média", "Fechamento"])
for i, r in enumerate(csv.DictReader(open(AQUI / "dados" / "cambio.csv", encoding="utf-8"), delimiter=";")):
    por(camb, f"A{5+i}", int(r["mes"]), "0")
    por(camb, f"B{5+i}", float(r["media"]), "0.0000", "0000FF")
    por(camb, f"C{5+i}", float(r["fechamento"]), "0.0000", "0000FF")
por(camb, "A20", "Histórico"), por(camb, "B20", 4.90, "0.0000", "0000FF"), por(camb, "C20", 5.30, "0.0000", "0000FF")
por(camb, "A21", "B20: câmbio do capital. C20: câmbio das reservas até 2024. Hipotéticos.", cor="6B5650")
nome("fechamento", "Camb" + "io!$C$5:$C$17"), nome("medias", "Cambio!$B$5:$B$17")
nome("mes", "Painel!$B$5")
nome("taxafim", "Painel!$B$6")

cab(cont, 4, ["Conta", "Nome", "Grupo", "Do grupo"])
for i, (c, n, g, r) in enumerate(gb.CONTAS):
    for col, v in zip("ABCD", (c, n, g, r)):
        por(cont, f"{col}{5+i}", v)
cab(cont, 4, ["Empresa", "Nome", "Parte da holding", "Moeda"], 6)
for col, w in zip("FGHI", (10, 26, 16, 10)):
    cont.column_dimensions[col].width = w
for i, (k, (n, p, m)) in enumerate(gb.EMPRESAS.items()):
    por(cont, f"F{5+i}", k), por(cont, f"G{5+i}", n), por(cont, f"H{5+i}", p, "0%", "0000FF"), por(cont, f"I{5+i}", m)
por(cont, "F12", "Margem de Alimentos na venda ao grupo"), por(cont, "I12", gb.MARGEM, "0%", "0000FF")
nome("margem", "Contas!$I$12")
PARTE = {k: f"Contas!$H${5+i}" for i, k in enumerate(EMP)}

linhas = list(csv.DictReader(open(AQUI / "dados" / "lancamentos.csv", encoding="utf-8"), delimiter=";"))
cab(lanc, 4, ["Empresa", "Mês", "Conta", "Contraparte", "Valor na moeda", "Resultado em R$", "Histórico"])
for i, r in enumerate(linhas):
    n = 5 + i
    lanc.cell(n, 1, r["empresa"]), lanc.cell(n, 2, int(r["mes"])), lanc.cell(n, 3, r["conta"]), lanc.cell(n, 4, r["contraparte"] or None)
    lanc.cell(n, 5, float(r["valor"])).number_format = '#,##0.00;(#,##0.00);-'
    f = f'=IF(A{n}="USA",ROUND(E{n}*INDEX(medias,B{n}+1),2),E{n})' if r["conta"][0] in "4567" else None
    lanc.cell(n, 6, f).number_format = '#,##0.00;(#,##0.00);-'
    lanc.cell(n, 7, r["historico"])
    for c in range(1, 8):
        lanc.cell(n, c).font = fonte(color="0000FF" if c == 5 else "000000")
U = 4 + len(linhas)
lanc.freeze_panes = "A5"
lanc.auto_filter.ref = f"A4:G{U}"
for nm, col in (("lempresa", "A"), ("lmes", "B"), ("lconta", "C"), ("lcontra", "D"), ("lvalor", "E"), ("lreais", "F")):
    nome(nm, f"Lancamentos!${col}$5:${col}${U}")

cab(esto, 4, ["Empresa", "Mês", "Estoque na moeda", "Em R$"])
for i, r in enumerate(csv.DictReader(open(AQUI / "dados" / "estoquedogrupo.csv", encoding="utf-8"), delimiter=";")):
    n = 5 + i
    por(esto, f"A{n}", r["empresa"]), por(esto, f"B{n}", int(r["mes"]), "0"), por(esto, f"C{n}", float(r["estoque comprado de Alimentos"]), N, "0000FF")
    por(esto, f"D{n}", f'=IF(A{n}="USA",C{n}*INDEX(fechamento,B{n}+1),C{n})', N)
ue = 4 + 24
nome("lucroestoque", "Prova!$B$24")

# ---- ajustes
cab(ajus, 4, ["Empresa", "Mês", "Conta", "Nome da conta", "Valor", "Motivo"])
F, J = gb.FRETE_ESQUECIDO, gb.JUROS_ERRADO
itens = [("ALI", 12, "5.02", F, "Nota de frete da Logística de 30/12 que Alimentos não lançou"), ("ALI", 12, "2.02", -F, "Idem"),
         ("ALI", 12, "2.06", f"=-E8", "Imposto de renda de 34% sobre o frete"), ("ALI", 12, "7.01", f"=-ROUND(E5*0.34,2)", "Idem"),
         ("VAR", 12, "6.02", J, "Juros de dezembro do empréstimo da holding lançados a menos pelo Varejo"), ("VAR", 12, "2.04", -J, "Idem"),
         ("VAR", 12, "2.06", "=-E12", "Imposto de renda de 34% sobre os juros"), ("VAR", 12, "7.01", "=-ROUND(E9*0.34,2)", "Idem")]
for i in range(30):
    n = 5 + i
    e, m, c, v, h = itens[i] if i < len(itens) else (None,) * 5
    por(ajus, f"A{n}", e, cor="0000FF"), por(ajus, f"B{n}", m, "0", "0000FF"), por(ajus, f"C{n}", c, cor="0000FF")
    por(ajus, f"D{n}", f'=IF(C{n}="","",INDEX(Contas!$B$5:$B${4+len(gb.CONTAS)},MATCH(C{n},Contas!$A$5:$A${4+len(gb.CONTAS)},0)))')
    por(ajus, f"E{n}", v, '#,##0.00;(#,##0.00);-', "000000" if isinstance(v, str) else "0000FF"), por(ajus, f"F{n}", h, cor="0000FF")
por(ajus, "D36", "Soma, que deve ser zero", negrito=True), por(ajus, "E36", "=SUM(E5:E34)", '#,##0.00;(#,##0.00);-', negrito=True)
for nm, col in (("aempresa", "A"), ("ames", "B"), ("aconta", "C"), ("avalor", "E")):
    nome(nm, f"Ajustes!${col}$5:${col}$34")

# ---- papel de trabalho
COL = {e: L(2 + i) for i, e in enumerate(EMP)}             # B a F
cab(cons, 4, ["Conta"] + [gb.EMPRESAS[e][0] for e in EMP] + ["Soma", "Ajustes", "Saldos entre empresas", "Receitas e custos internos", "Lucro no estoque", "Investimento e patrimônio", "Total eliminado", "Consolidado"])
cons.row_dimensions[4].height = 44
LIN = {}
n = 5
for g in ("Ativo", "Passivo", "Patrimônio", "Resultado"):
    por(cons, f"A{n}", g, negrito=True, cor=VINHO)
    n += 1
    for c, rot, gg, _ in gb.CONTAS:
        if gg == g:
            LIN[c] = n
            n += 1
    if g == "Patrimônio":
        LIN["3.04"] = n
        n += 1
FIMC = n
ROT = {c: r for c, r, _, _ in gb.CONTAS} | {"3.04": "Participação dos minoritários"}
soma_mes = lambda alvo, e, c: f'SUMIFS({alvo},lempresa,"{e}",lconta,"{c}",lmes,"<="&mes)'
for c, r in LIN.items():
    por(cons, f"A{r}", ROT[c])
    for e in EMP:
        if c == "3.04":
            f = 0
        elif e != "USA":
            f = "=" + soma_mes("lvalor", e, c)
        elif c == "3.01":
            f = f"={soma_mes('lvalor', e, c)}*Cambio!$B$20"
        elif c == "3.02":
            f = f"={soma_mes('lvalor', e, c)}*Cambio!$C$20"
        elif c == "3.03":
            f = "=-(" + "+".join(f"{COL[e]}{LIN[k]}" for k in LIN if k not in ("3.03", "3.04")) + ")"
        elif c[0] in "12":
            f = f"={soma_mes('lvalor', e, c)}*taxafim"
        else:
            f = "=" + soma_mes("lreais", e, c)
        por(cons, f"{COL[e]}{r}", f, N)
    por(cons, f"G{r}", f"=SUM(B{r}:F{r})", N, negrito=True)
    por(cons, f"H{r}", f'=SUMIFS(avalor,aconta,"{c}",ames,"<="&mes)', N)
    # saldos entre empresas: zera as contas do grupo; se sobrar diferença, ela aparece em Conciliacao e na conferência
    por(cons, f"I{r}", f"=-(G{r}+H{r})" if c in ("1.03", "1.06", "1.07", "2.02", "2.04", "2.07") else 0, N)
    por(cons, f"J{r}", {"4.02": f"=-G{r}", "5.01": f"=G{LIN['4.02']}", "4.03": f"=-(G{r}+H{r})", "5.02": f"=-(G{r}+H{r})", "6.01": f"=-(G{r}+H{r})", "6.02": f"=-(G{r}+H{r})"}.get(c, 0), N)
    por(cons, f"K{r}", {"1.04": "=-lucroestoque", "5.01": "=lucroestoque"}.get(c, 0), N)
    sub = [COL[e] for e in EMP if e != "HOL"]
    f = 0
    if c == "1.10":
        f = f"=-G{r}"
    elif c in ("3.01", "3.02", "3.03"):
        f = "=-(" + "+".join(f"{k}{r}" for k in sub) + ")"
    elif c == "6.05":
        f = f"=-G{r}"
    elif c == "3.04":
        f = "=" + "+".join(f"(1-{PARTE[e]})*({COL[e]}{LIN['3.01']}+{COL[e]}{LIN['3.02']}+{COL[e]}{LIN['3.03']})" for e in EMP if e != "HOL")
    por(cons, f"L{r}", f, N)
    por(cons, f"M{r}", f"=SUM(I{r}:L{r})", N)
    por(cons, f"N{r}", f"=G{r}+H{r}+M{r}", N, negrito=True, fundo=ROSA)
por(cons, f"A{FIMC}", "Soma, que deve ser zero", negrito=True, fundo=ROSA)
for i in range(2, 15):
    k = L(i)
    por(cons, f"{k}{FIMC}", f"=ROUND(SUM({k}6:{k}{FIMC-1}),2)", N, negrito=True, fundo=ROSA)
cons.freeze_panes = "B5"
R = lambda c, col="N": f"Consolidacao!{col}{LIN[c]}"
RES = [c for c in LIN if c[0] in "4567"]

# ---- demonstrações
cab(demo, 4, ["Resultado do ano até o mês", "R$", "% da receita"])
dre = [("Receita de clientes", f"=-{R('4.01')}", True), ("Impostos sobre vendas", f"=-{R('4.04')}", False), ("Receita líquida", "=B5+B6", True), ("Custo das vendas", f"=-{R('5.01')}", False), ("Lucro bruto", "=B7+B8", True),
       ("Pessoal", f"=-{R('5.03')}", False), ("Despesas administrativas", f"=-{R('5.04')}", False), ("Depreciação", f"=-{R('5.05')}", False), ("Lucro da operação", "=SUM(B9:B12)", True), ("Juros bancários", f"=-{R('6.03')}", False),
       ("Variação cambial", f"=-{R('6.04')}", False), ("Lucro antes do imposto de renda", "=SUM(B13:B15)", True), ("Imposto de renda", f"=-{R('7.01')}", False), ("Lucro do grupo", "=B16+B17", True),
       ("Parte dos minoritários", "=Prova!F12", False), ("Parte da holding", "=B18-B19", True)]
for i, (a, f, forte) in enumerate(dre):
    n = 5 + i
    por(demo, f"A{n}", a, negrito=forte, fundo=ROSA if forte else None)
    por(demo, f"B{n}", f, N, negrito=forte, fundo=ROSA if forte else None)
    por(demo, f"C{n}", f"=IF($B$7=0,0,B{n}/$B$7)", "0.0%;(0.0%);-", negrito=forte, fundo=ROSA if forte else None)
cab(demo, 4, ["Balanço no fim do mês", "R$"], 5)
ativo = ["1.01", "1.02", "1.04", "1.08", "1.09", "1.11"]
passivo = ["2.01", "2.03", "2.05", "2.06", "2.08"]
n = 5
for c in ativo:
    por(demo, f"E{n}", ROT[c]), por(demo, f"F{n}", "=" + R(c), N)
    n += 1
por(demo, f"E{n}", "Total do ativo", negrito=True, fundo=ROSA), por(demo, f"F{n}", f"=SUM(F5:F{n-1})", N, negrito=True, fundo=ROSA)
ta, n = n, n + 1
p0 = n
for c in passivo:
    por(demo, f"E{n}", ROT[c]), por(demo, f"F{n}", "=-" + R(c), N)
    n += 1
por(demo, f"E{n}", "Total do passivo", negrito=True, fundo=ROSA), por(demo, f"F{n}", f"=SUM(F{p0}:F{n-1})", N, negrito=True, fundo=ROSA)
tp, n = n, n + 1
pls = [("Capital social", "=-" + R("3.01")), ("Reservas de lucros", "=-" + R("3.02")), ("Ajuste de conversão", "=-" + R("3.03")), ("Lucro do ano, parte da holding", "=B20"), ("Minoritários", f"=-{R('3.04')}+B19")]
q0 = n
for a, f in pls:
    por(demo, f"E{n}", a), por(demo, f"F{n}", f, N)
    n += 1
por(demo, f"E{n}", "Total do patrimônio", negrito=True, fundo=ROSA), por(demo, f"F{n}", f"=SUM(F{q0}:F{n-1})", N, negrito=True, fundo=ROSA)
tq = n
por(demo, f"E{n+1}", "Passivo e patrimônio", negrito=True, fundo=ROSA), por(demo, f"F{n+1}", f"=F{tp}+F{tq}", N, negrito=True, fundo=ROSA)
tpp = n + 1

# ---- conciliação
cab(conc, 4, ["Par", "Uma empresa registra", "A outra registra", "Diferença", "Ajuste feito", "Diferença depois do ajuste", "Situação"])
par = lambda e, c, k: f'SUMIFS({"lvalor" if c[0] in "12" else "lreais"},lempresa,"{e}",lconta,"{c}",lcontra,"{k}",lmes,"<="&mes)' + ("*taxafim" if e == "USA" and c[0] in "12" else "")
aj = lambda e, c: f'SUMIFS(avalor,aempresa,"{e}",aconta,"{c}",ames,"<="&mes)'
pares = [("Alimentos vende ao Varejo: a receber e a pagar", ("ALI", "1.03", "VAR"), ("VAR", "2.02", "ALI")), ("Alimentos exporta para USA: a receber e a pagar", ("ALI", "1.03", "USA"), ("USA", "2.02", "ALI")),
         ("Logística cobra Alimentos: a receber e a pagar", ("LOG", "1.03", "ALI"), ("ALI", "2.02", "LOG")), ("Logística cobra Varejo: a receber e a pagar", ("LOG", "1.03", "VAR"), ("VAR", "2.02", "LOG")),
         ("Holding empresta à Logística: a receber e a pagar", ("HOL", "1.06", "LOG"), ("LOG", "2.04", "HOL")), ("Holding empresta ao Varejo: a receber e a pagar", ("HOL", "1.06", "VAR"), ("VAR", "2.04", "HOL")),
         ("Dividendos de Alimentos: a receber e a pagar", ("HOL", "1.07", "ALI"), ("ALI", "2.07", "HOL")), ("Dividendos do Varejo: a receber e a pagar", ("HOL", "1.07", "VAR"), ("VAR", "2.07", "HOL")),
         ("Frete da Logística para Alimentos: receita e despesa", ("LOG", "4.03", "ALI"), ("ALI", "5.02", "LOG")), ("Frete da Logística para o Varejo: receita e despesa", ("LOG", "4.03", "VAR"), ("VAR", "5.02", "LOG")),
         ("Juros da holding à Logística: receita e despesa", ("HOL", "6.01", "LOG"), ("LOG", "6.02", "HOL")), ("Juros da holding ao Varejo: receita e despesa", ("HOL", "6.01", "VAR"), ("VAR", "6.02", "HOL"))]
AJP = {2: ("ALI", "2.02"), 5: ("VAR", "2.04"), 8: ("ALI", "5.02"), 11: ("VAR", "6.02")}
for i, (t, a, b) in enumerate(pares):
    n = 5 + i
    s = "" if a[1][0] == "1" else "-"
    por(conc, f"A{n}", t)
    por(conc, f"B{n}", f"={s}{par(*a)}", N), por(conc, f"C{n}", f"={'-' if s == '' else ''}{par(*b)}", N)
    por(conc, f"D{n}", f"=ROUND(B{n}-C{n},2)", N, negrito=True)
    por(conc, f"E{n}", f"={'-' if s == '' else ''}{aj(*AJP[i])}" if i in AJP else 0, N)
    por(conc, f"F{n}", f"=ROUND(D{n}-E{n},2)", N, negrito=True)
    por(conc, f"G{n}", f'=IF(ABS(F{n})>=1,"investigar",IF(ABS(D{n})>=1,"diferença explicada por ajuste","ok"))')
conc.conditional_formatting.add("G5:G16", CellIsRule(operator="equal", formula=['"investigar"'], font=Font(name="Arial", color="FFFFFF", bold=True), fill=PatternFill("solid", bgColor=VINHO)))
conc.conditional_formatting.add("G5:G16", CellIsRule(operator="equal", formula=['"diferença explicada por ajuste"'], fill=PatternFill("solid", bgColor="F2D5D9")))
por(conc, "A18", "Os erros foram plantados de propósito: uma nota de frete de 30/12 que Alimentos não lançou e juros de dezembro que o Varejo lançou a menos.", cor="6B5650")

# ---- conversão
cab(conv, 4, ["Prova do ajuste de conversão", "US$", "Câmbio", "R$"])
us = lambda c, op="<=": f'SUMIFS(lvalor,lempresa,"USA",lconta,"{c}",lmes,"{op}"&mes)'
por(conv, "A5", "Patrimônio na abertura"), por(conv, "B5", '=-(SUMIFS(lvalor,lempresa,"USA",lconta,"3.01",lmes,0)+SUMIFS(lvalor,lempresa,"USA",lconta,"3.02",lmes,0))', N), por(conv, "C5", "=taxafim", "0.0000"), por(conv, "D5", "=B5*C5", N)
por(conv, "A6", "Lucro do ano até o mês"), por(conv, "B6", '=-(' + "+".join(us(c) for c in RES if c not in ("6.05",)) + ')', N), por(conv, "C6", "=taxafim", "0.0000"), por(conv, "D6", "=B6*C6", N)
por(conv, "A7", "Patrimônio pelo câmbio de fechamento", negrito=True), por(conv, "B7", "=B5+B6", N, negrito=True), por(conv, "D7", "=D5+D6", N, negrito=True)
por(conv, "A9", "Capital pelo câmbio histórico"), por(conv, "D9", "=-" + R("3.01", "F"), N)
por(conv, "A10", "Reservas pelo câmbio histórico"), por(conv, "D10", "=-" + R("3.02", "F"), N)
por(conv, "A11", "Lucro pela média de cada mês"), por(conv, "D11", "=-(" + "+".join(R(c, "F") for c in RES) + ")", N)
por(conv, "A12", "Ajuste de conversão, por diferença", negrito=True), por(conv, "D12", "=D7-D9-D10-D11", N, negrito=True)
por(conv, "A13", "Ajuste de conversão no papel de trabalho", negrito=True), por(conv, "D13", "=-" + R("3.03", "F"), N, negrito=True)

# ---- prova
cab(prov, 4, ["Lucro de cada controlada e parte dos minoritários", "Alimentos", "Logística", "Varejo", "USA", "Total"])
subs = ["ALI", "LOG", "VAR", "USA"]
rot = ["Lucro nos livros, em R$", "Ajustes de consolidação", "Lucro ajustado", "Parte dos minoritários (%)"]
for j, e in enumerate(subs):
    k = L(2 + j)
    por(prov, f"{k}5", "=-(" + "+".join(R(c, COL[e]) for c in RES) + ")", N)
    por(prov, f"{k}6", "=-(" + "+".join(aj(e, c) for c in ("5.02", "6.02", "7.01")) + ")", N)
    por(prov, f"{k}7", f"={k}5+{k}6", N, negrito=True)
    por(prov, f"{k}8", f"=1-{PARTE[e]}", "0%")
    por(prov, f"{k}12", f"={k}7*{k}8", N, negrito=True)
for i, t in enumerate(rot):
    por(prov, f"A{5+i}", t, negrito=i == 2)
por(prov, "A12", "Lucro dos minoritários", negrito=True)
for r in (5, 6, 7, 12):
    por(prov, f"F{r}", f"=SUM(B{r}:E{r})", N, negrito=True)
cab(prov, 15, ["Do lucro e do patrimônio da holding ao consolidado", "Lucro", "Patrimônio"])
por(prov, "A16", "Nos livros da holding"), por(prov, "B16", "=-(" + "+".join(R(c, "B") for c in RES) + ")", N), por(prov, "C16", "=-(" + "+".join(R(c, "B") for c in ["3.01", "3.02", "3.03"] + RES) + ")", N)
por(prov, "A17", "Ajustes de consolidação, parte da holding"), por(prov, "B17", "=" + "+".join(f"{L(2+j)}6*(1-{L(2+j)}8)" for j in range(4)), N), por(prov, "C17", "=B17", N)
por(prov, "A18", "Lucro ainda não realizado no estoque"), por(prov, "B18", "=-lucroestoque", N), por(prov, "C18", "=-lucroestoque", N)
por(prov, "A19", "Esperado no consolidado", negrito=True), por(prov, "B19", "=SUM(B16:B18)", N, negrito=True), por(prov, "C19", "=SUM(C16:C18)", N, negrito=True)
por(prov, "A20", "Obtido no consolidado", negrito=True), por(prov, "B20", "=Demonstracoes!B20", N, negrito=True), por(prov, "C20", f"=SUM(Demonstracoes!F{q0}:F{q0+3})", N, negrito=True)
por(prov, "A21", "Diferença", negrito=True), por(prov, "B21", "=ROUND(B19-B20,0)", N, negrito=True), por(prov, "C21", "=ROUND(C19-C20,0)", N, negrito=True)
por(prov, "A24", "Lucro de Alimentos no estoque do grupo (estoque x margem)", negrito=True), por(prov, "B24", f"=ROUND(SUMIFS(EstoqueGrupo!$D$5:$D${ue},EstoqueGrupo!$B$5:$B${ue},mes)*margem,2)", N, negrito=True)
por(prov, "A25", "Na abertura não havia estoque comprado do grupo. Sem efeito de imposto diferido.", cor="6B5650")
cab(prov, 28, ["Conferências", "Valor", "Situação"])
testes = [("Débitos e créditos de cada empresa até o mês", "=MAX(" + ",".join(f"ABS(Consolidacao!{COL[e]}{FIMC})" for e in EMP) + ")"),
          ("Ajustes somam zero", "=Ajustes!E36"), ("Colunas de eliminação somam zero", f"=SUMPRODUCT(ABS(Consolidacao!I{FIMC}:L{FIMC}))"), ("Ativo menos passivo e patrimônio", f"=Demonstracoes!F{ta}-Demonstracoes!F{tpp}"),
          ("Saldos entre empresas sem explicação", "=SUMPRODUCT(ABS(Conciliacao!F5:F16))"), ("Lucro da holding levado ao consolidado", "=B21"), ("Patrimônio da holding levado ao consolidado", "=C21"),
          ("Ajuste de conversão por dois caminhos", "=Conversao!D12-Conversao!D13"), ("Investimento na holding contra patrimônio das controladas", "=" + R("1.10", "B") + "+" + "+".join(f"{PARTE[e]}*(" + "+".join(R(c, COL[e]) for c in ["3.01", "3.02", "3.03"] + RES) + ")" for e in subs))]
for i, (t, f) in enumerate(testes):
    n = 29 + i
    por(prov, f"A{n}", t), por(prov, f"B{n}", f, '#,##0.00;(#,##0.00);0.00'), por(prov, f"C{n}", f'=IF(ABS(B{n})<1,"ok","rever")', negrito=True)
UT = 28 + len(testes)

# ---- painel
por(painel, "A4", "Mês", negrito=True), por(painel, "B4", "dezembro", cor="0000FF", negrito=True, fundo="FFFF00")
dv = DataValidation(type="list", formula1='"' + ",".join(MESES) + '"', allow_blank=False)
painel.add_data_validation(dv), dv.add("B4")
por(painel, "A5", "Número do mês"), por(painel, "B5", '=MATCH(B4,{"' + '","'.join(MESES) + '"},0)', "0")
por(painel, "A6", "Dólar no fechamento do mês"), por(painel, "B6", "=INDEX(fechamento,mes+1)", "0.0000")
cab(painel, 8, ["", "Soma das empresas", "Consolidado", "Diferença", "Inflado em"])
kp = [("Receita", "=-(" + "+".join(R(c, "G") for c in ("4.01", "4.02", "4.03")) + ")", "=Demonstracoes!B5"), ("Lucro", "=-(" + "+".join(R(c, "G") for c in RES) + ")", "=Demonstracoes!B18"),
      ("Ativo total", "=" + "+".join(R(c, "G") for c in LIN if c[0] == "1"), f"=Demonstracoes!F{ta}"), ("Patrimônio", "=-(" + "+".join(R(c, "G") for c in ["3.01", "3.02", "3.03"] + RES) + ")", f"=Demonstracoes!F{tq}")]
for i, (a, s, c) in enumerate(kp):
    n = 9 + i
    por(painel, f"A{n}", a, negrito=True), por(painel, f"B{n}", s, N), por(painel, f"C{n}", c, N, negrito=True), por(painel, f"D{n}", f"=B{n}-C{n}", N), por(painel, f"E{n}", f"=IF(C{n}=0,0,D{n}/C{n})", "0%")
cab(painel, 15, ["Por empresa, em R$"] + [gb.EMPRESAS[e][0] for e in EMP] + ["Consolidado"])
painel.row_dimensions[15].height = 30
por(painel, "A16", "Receita de clientes e do grupo"), por(painel, "A17", "Lucro"), por(painel, "A18", "Vendas dentro do grupo (% da receita)")
for e in EMP:
    k = COL[e]
    por(painel, f"{k}16", "=-(" + "+".join(R(c, k) for c in ("4.01", "4.02", "4.03")) + ")", N), por(painel, f"{k}17", "=-(" + "+".join(R(c, k) for c in RES) + ")", N)
    por(painel, f"{k}18", f"=IF({k}16=0,0,-({R('4.02', k)}+{R('4.03', k)})/{k}16)", "0%;-0%;-")
por(painel, "G16", "=C9", N, negrito=True), por(painel, "G17", "=C10", N, negrito=True)
por(painel, "A20", "Diferenças entre empresas encontradas", negrito=True), por(painel, "B20", '=COUNTIF(Conciliacao!G5:G16,"diferença*")+COUNTIF(Conciliacao!G5:G16,"investigar")', "0", negrito=True)
por(painel, "A21", "Ainda sem explicação", negrito=True), por(painel, "B21", '=COUNTIF(Conciliacao!G5:G16,"investigar")', "0", negrito=True)
por(painel, "A22", "Conferências", negrito=True), por(painel, "B22", f'=IF(COUNTIF(Prova!C29:C{UT},"ok")={len(testes)},"ok","rever")', negrito=True)
b = BarChart()
b.add_data(Reference(painel, min_col=2, max_col=3, min_row=8, max_row=12), titles_from_data=True)
b.set_categories(Reference(painel, min_col=1, min_row=9, max_row=12))
b.title, b.roundedCorners, b.height, b.width, b.gapWidth = "Somar não é consolidar (R$)", False, 8, 20, 60
b.title.overlay = b.legend.overlay = False
b.legend.position = "b"
b.x_axis.delete = b.y_axis.delete = False
b.y_axis.number_format = '#,##0,,"  mi"'
b.series[0].graphicalProperties.solidFill, b.series[1].graphicalProperties.solidFill = CINZA, VINHO
painel.add_chart(b, "A25")

for ws in wb:
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.sheet_properties.tabColor = VINHO if ws.title in ("Painel", "Demonstracoes", "Conciliacao") else CINZA
wb.active = 0
wb.properties.creator = "Rodolfo Ribeiro"
wb.save(AQUI / "CincoEmpresas.xlsx")
