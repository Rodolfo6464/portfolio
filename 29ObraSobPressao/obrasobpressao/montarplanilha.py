"""Monta ObraSobPressao.xlsx com fórmulas vivas. Preços: SINAPI. Etapas, prazo e canteiro: hipotéticos."""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from base import ETAPAS, FIM_DADO, MESES_OBRA, PADRAO, UF, custos, meses

AQUI = Path(__file__).parent
VINHO, ROSA, CINZA = "7A1F2B", "F5E6DC", "B8C2CC"
NOMES = "jan fev mar abr mai jun jul ago set out nov dez".split()
SIG = sorted(UF.values())
wb = Workbook()
fino = Side(style="thin", color="E8DCD3")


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
        c.alignment = Alignment(horizontal="left" if i == 0 and col == 1 else "center", vertical="center", wrap_text=True)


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


rot = lambda m: f"{NOMES[m % 100 - 1]} {m // 100}"
wb.remove(wb.active)
P = aba("Painel", [44, 18, 4, 44, 18, 12], "Obra sob pressão: quanto do estouro é preço e quanto é atraso?", "Mude as células amarelas. Preço do metro quadrado do IBGE; etapas, prazo e canteiro são hipotéticos.")

# ------------------------------------------------ Preços: uma linha por mês, material e mão de obra lado a lado
D = custos()
hist = sorted(D["RN"])
todos = meses(hist[0], len(hist) + MESES_OBRA)
q = aba("Precos", [12, 11] + [9] * 54, "Custo do metro quadrado por estado", "IBGE, SINAPI sem desoneração da folha, em R$. Depois de nov 2026, os valores são projetados com a taxa do Painel.")
cab(q, 4, ["Mês", "Origem"] + [f"{u} mat" for u in SIG] + [f"{u} mão" for u in SIG])
for i, m in enumerate(todos):
    n = 5 + i
    por(q, f"A{n}", rot(m))
    por(q, f"B{n}", "IBGE" if m <= FIM_DADO else "projeção")
    for b in (0, 1):
        for j, u in enumerate(SIG):
            col = L(3 + 27 * b + j)
            if m <= FIM_DADO:
                por(q, f"{col}{n}", D[u][m][b], "#,##0.00", "0000FF")
            else:
                por(q, f"{col}{n}", f"={col}{n - 1}*(1+projecao)^(1/12)", "#,##0.00")
q.freeze_panes = "C5"
p1, pn = 5, 4 + len(todos)
hn = 4 + len(hist)

# ------------------------------------------------ Etapas
e = aba("Etapas", [38, 14, 14, 12, 12], "Etapas da obra", "Partes e tempos hipotéticos, para um prédio pequeno. Começo e fim em parte do prazo.")
cab(e, 4, ["Etapa", "Parte do material", "Parte da mão de obra", "Começo", "Fim"])
for i, x in enumerate(ETAPAS):
    por(e, f"A{5 + i}", x[0])
    for col, v in zip("BCDE", x[1:]):
        por(e, f"{col}{5 + i}", v, "0%", "0000FF", fundo="FFFF99")
e1, en = 5, 4 + len(ETAPAS)
por(e, f"A{en + 1}", "Total, que deve ser 100%", negrito=True)
for col in "BC":
    por(e, f"{col}{en + 1}", f"=SUM({col}{e1}:{col}{en})", "0%", negrito=True)

# ------------------------------------------------ Mensal: andamento e custo com e sem atraso
m = aba("Mensal", [8, 12] + [13] * 12, "Mês a mês", "Andamento da obra e custo pago com o preço de cada mês. Colunas com atraso usam o prazo mais o atraso.")
cab(m, 4, ["Mês", "Quando", "Índice material", "Índice mão de obra", "Material feito", "Mão de obra feita", "Canteiro", "Custo no prazo", "Material com atraso", "Mão de obra com atraso", "Canteiro com atraso", "Custo com atraso", "Orçado acumulado", "Pago acumulado"])
feito = lambda c, fr: f"SUMPRODUCT(Etapas!${c}${e1}:${c}${en},((({fr})>Etapas!$D${e1}:$D${en})*(({fr})<Etapas!$E${e1}:$E${en})*(({fr})-Etapas!$D${e1}:$D${en})/(Etapas!$E${e1}:$E${en}-Etapas!$D${e1}:$D${en})+(({fr})>=Etapas!$E${e1}:$E${en})))"
for i in range(MESES_OBRA):
    n = 5 + i
    por(m, f"A{n}", i + 1)
    por(m, f"B{n}", f"=INDEX(Precos!$A${p1}:$A${pn},linha+A{n}-1)")
    por(m, f"C{n}", f"=INDEX(Precos!$C${p1}:$AC${pn},linha+A{n}-1,coluna)/material0", "0.0000")
    por(m, f"D{n}", f"=INDEX(Precos!$AD${p1}:$BD${pn},linha+A{n}-1,coluna)/mao0", "0.0000")
    for cm, cl, cc, t in (("E", "F", "G", "prazo"), ("I", "J", "K", "(prazo+atraso)")):
        for col, part in ((cm, "B"), (cl, "C")):
            por(m, f"{col}{n}", f"={feito(part, f'MIN(1,A{n}/{t})')}-{feito(part, f'MIN(1,(A{n}-1)/{t})')}", "0.0%")
        por(m, f"{cc}{n}", f"=IF(A{n}<={t},1/prazo,0)", "0.0%")
    for alvo, a_, b_, c_ in (("H", "E", "F", "G"), ("L", "I", "J", "K")):
        por(m, f"{alvo}{n}", f"=orcmat*{a_}{n}*C{n}+orcmao*{b_}{n}*D{n}+orccant*{c_}{n}*D{n}", "#,##0")
    por(m, f"M{n}", f"=orcmat*SUM(E$5:E{n})+orcmao*SUM(F$5:F{n})+orccant*SUM(G$5:G{n})", "#,##0")
    por(m, f"N{n}", f"=SUM(L$5:L{n})", "#,##0")
mn = 4 + MESES_OBRA
m.freeze_panes = "C5"

# ------------------------------------------------ Estados e Histórico: a mesma obra em outro lugar e em outra época
s = aba("Estados", [10, 14, 14, 14, 14, 14], "A mesma obra nos 27 estados", "Mesmo começo, prazo e atraso do Painel. Só mudam os preços.")
cab(s, 4, ["Estado", "Custo do m² no começo", "Orçado", "Pago", "Estouro", "Posição"])


def pago(col, l0, atr):
    """Custo total com os preços da coluna col (posição do estado) a partir da linha l0."""
    a, b, c = ("I", "J", "K") if atr else ("E", "F", "G")
    fm = lambda base: f"INDEX(Precos!${base[0]}${p1}:${base[1]}${pn},{l0},{col}):INDEX(Precos!${base[0]}${p1}:${base[1]}${pn},{l0}+{MESES_OBRA - 1},{col})"
    mat, mao = fm(("C", "AC")), fm(("AD", "BD"))
    return f"area*(SUMPRODUCT(Mensal!${a}$5:${a}${mn},{mat})+SUMPRODUCT(Mensal!${b}$5:${b}${mn},{mao})+canteiro*INDEX(Precos!$C${p1}:$AC${pn},{l0},{col})/INDEX(Precos!$AD${p1}:$BD${pn},{l0},{col})*SUMPRODUCT(Mensal!${c}$5:${c}${mn},{mao})+canteiro*SUMPRODUCT(Mensal!${c}$5:${c}${mn},{mao}))"


for j, u in enumerate(SIG):
    n = 5 + j
    por(s, f"A{n}", u)
    por(s, f"B{n}", f"=INDEX(Precos!$C${p1}:$AC${pn},linha,{j + 1})+INDEX(Precos!$AD${p1}:$BD${pn},linha,{j + 1})", "#,##0.00")
    por(s, f"C{n}", f"=area*B{n}*(1+canteiro)", "#,##0")
    por(s, f"D{n}", f"={pago(j + 1, 'linha', True)}", "#,##0")
    por(s, f"E{n}", f"=D{n}/C{n}-1", "0.0%")
    por(s, f"F{n}", f"=RANK(E{n},E$5:E$31)", "0")

h = aba("Historico", [12, 14, 14, 14, 16], "E se a obra tivesse começado em outro mês?", "Estado e prazo do Painel, sem atraso. Só obras que terminariam até nov 2026, com preço real do começo ao fim.")
cab(h, 4, ["Começo", "Estouro", "Passou da reserva", "Reserva", "Mês válido"])
nh = len(hist) - 11  # a obra mais curta aceita tem 12 meses
for i in range(nh):
    n = 5 + i
    por(h, f"A{n}", rot(hist[i]))
    por(h, f"E{n}", f"=IF({i + 1}+prazo-1<={len(hist)},1,0)", "0")
    por(h, f"B{n}", f'=IF(E{n}=1,{pago("coluna", i + 1, False)}/(area*(INDEX(Precos!$C${p1}:$AC${pn},{i + 1},coluna)+INDEX(Precos!$AD${p1}:$BD${pn},{i + 1},coluna))*(1+canteiro))-1,"")', "0.0%")
    por(h, f"C{n}", f'=IF(E{n}=1,IF(B{n}>reserva,1,0),"")', "0")
    por(h, f"D{n}", "=reserva", "0.0%")
h1, hf = 5, 4 + nh

# ------------------------------------------------ Painel
cab(P, 4, ["Escolhas", "Valor"])
AM = "FFFF99"
linhas = [("Estado", PADRAO["uf"], None, "uf"), ("Mês de começo", rot(PADRAO["inicio"]), None, "inicio"), ("Área construída (m²)", PADRAO["area"], "#,##0", "area"), ("Prazo planejado (meses, de 12 a 24)", PADRAO["prazo"], "0", "prazo"), ("Atraso (meses, de 0 a 12)", PADRAO["atraso"], "0", "atraso"),
          ("Reserva para imprevistos", PADRAO["reserva"], "0.0%", "reserva"), ("Canteiro e administração (parte do custo direto)", PADRAO["canteiro"], "0.0%", "canteiro"), ("Inflação projetada depois de nov 2026", PADRAO["projecao"], "0.0%", "projecao")]
for i, (t, v, f, nm) in enumerate(linhas):
    por(P, f"A{5 + i}", t)
    por(P, f"B{5 + i}", v, f, "0000FF", True, AM).alignment = Alignment(horizontal="right")
    nome(nm, f"Painel!$B${5 + i}")
for ref, form in (("B5", f"=Estados!$A$5:$A$31"), ("B6", f"=Precos!$A${p1}:$A${hn}")):
    dv = DataValidation(type="list", formula1=form, allow_blank=False)
    P.add_data_validation(dv)
    dv.add(ref)
for ref, a, b in (("B8", 12, 24), ("B9", 0, 12)):
    dv = DataValidation(type="whole", operator="between", formula1=str(a), formula2=str(b), showErrorMessage=True, error=f"Use um número inteiro de {a} a {b}.")
    P.add_data_validation(dv)
    dv.add(ref)

cab(P, 14, ["Orçamento", "R$"])
res = [("Custo do metro quadrado no começo", "=material0+mao0", "#,##0.00"), ("Material", "=area*material0", "#,##0"), ("Mão de obra", "=area*mao0", "#,##0"), ("Canteiro e administração", "=canteiro*(orcmat+orcmao)", "#,##0"), ("Total orçado", "=B16+B17+B18", "#,##0"), ("Reserva", "=B19*reserva", "#,##0")]
for i, (t, f, fm) in enumerate(res):
    por(P, f"A{15 + i}", t, negrito=t.startswith("Total"))
    por(P, f"B{15 + i}", f, fm, negrito=t.startswith("Total"))
for nm, ref in (("orcmat", "Painel!$B$16"), ("orcmao", "Painel!$B$17"), ("orccant", "Painel!$B$18"), ("orcado", "Painel!$B$19")):
    nome(nm, ref)

cab(P, 4, ["O que aconteceu", "R$", "Do orçado"], 4)
P["D4"].alignment = Alignment(horizontal="left")
causa = [("Material mais caro", f"=orcmat*(SUMPRODUCT(Mensal!E5:E{mn},Mensal!C5:C{mn})-1)"), ("Mão de obra mais cara", f"=orcmao*(SUMPRODUCT(Mensal!F5:F{mn},Mensal!D5:D{mn})-1)+orccant*(SUMPRODUCT(Mensal!G5:G{mn},Mensal!D5:D{mn})-1)"), ("Atraso", f"=SUM(Mensal!L5:L{mn})-SUM(Mensal!H5:H{mn})")]
for i, (t, f) in enumerate(causa):
    por(P, f"D{5 + i}", t)
    por(P, f"E{5 + i}", f, "#,##0")
    por(P, f"F{5 + i}", f"=E{5 + i}/orcado", "0.0%")
por(P, "D8", "Estouro total", negrito=True); por(P, "E8", "=SUM(E5:E7)", "#,##0", negrito=True); por(P, "F8", "=E8/orcado", "0.0%", negrito=True)
por(P, "D9", "Custo final", negrito=True); por(P, "E9", "=orcado+E8", "#,##0", negrito=True)
por(P, "D10", "Falta depois de usar a reserva"); por(P, "E10", "=MAX(0,E8-B20)", "#,##0"); por(P, "F10", "=E10/orcado", "0.0%")
por(P, "D11", "Reserva que teria bastado"); por(P, "E11", "=MAX(0,F8)", "0.0%")
por(P, "D12", "Usa preço projetado?"); por(P, "E12", f'=IF(linha+prazo+atraso-1>{len(hist)},"sim","não")').alignment = Alignment(horizontal="right")

cab(P, 14, ["Neste estado e prazo, sem atraso", "Valor"], 4)
P["D14"].alignment = Alignment(horizontal="left")
hi = [("Obras simuladas, uma por mês de começo", f"=SUM(Historico!E{h1}:E{hf})", "0"), ("Estouro do meio", f"=MEDIAN(Historico!B{h1}:B{hf})", "0.0%"), ("Pior estouro", f"=MAX(Historico!B{h1}:B{hf})", "0.0%"), ("Começo da pior obra", f"=INDEX(Historico!A{h1}:A{hf},MATCH(E17,Historico!B{h1}:B{hf},0))", None), ("Obras em que a reserva não bastou", f"=SUM(Historico!C{h1}:C{hf})/E15", "0%"), ("Reserva que cobre 9 em cada 10", f"=PERCENTILE(Historico!B{h1}:B{hf},0.9)", "0.0%")]
for i, (t, f, fm) in enumerate(hi):
    por(P, f"D{15 + i}", t)
    por(P, f"E{15 + i}", f, fm).alignment = Alignment(horizontal="right")

nome("linha", "Conferencia!$B$5"); nome("coluna", "Conferencia!$B$6"); nome("material0", "Conferencia!$B$7"); nome("mao0", "Conferencia!$B$8")
b1 = BarChart(); b1.type, b1.title, b1.height, b1.width = "col", "Estouro por causa (R$)", 7.5, 13.5
b1.add_data(Reference(P, min_col=5, min_row=5, max_row=7)); b1.set_categories(Reference(P, min_col=4, min_row=5, max_row=7))
b1.series[0].graphicalProperties.solidFill, b1.legend, b1.gapWidth = VINHO, None, 60
l1 = LineChart(); l1.title, l1.height, l1.width = "Estouro por mês de começo, sem atraso", 7.5, 15.5
hg = h1 + len(hist) - 24  # último começo que vale para o maior prazo; depois dele a célula fica vazia e o gráfico cairia a zero
l1.add_data(Reference(h, min_col=2, min_row=h1, max_row=hg)); l1.add_data(Reference(h, min_col=4, min_row=h1, max_row=hg)); l1.set_categories(Reference(h, min_col=1, min_row=h1, max_row=hg))
from openpyxl.chart.series import SeriesLabel
for x, c, t in zip(l1.series, (VINHO, CINZA), ("estouro", "reserva")):
    x.graphicalProperties.line.solidFill, x.graphicalProperties.line.width, x.smooth, x.tx = c, 25000, False, SeriesLabel(v=t)
l1.legend.position, l1.y_axis.number_format, l1.x_axis.tickLblSkip = "b", "0%", 12
for g in (b1, l1):
    g.roundedCorners, g.x_axis.delete, g.y_axis.delete = False, False, False
    g.title.overlay = False
l1.legend.overlay = False
b1.y_axis.number_format = "#,##0"
P.add_chart(b1, "A23"); P.add_chart(l1, "D23")
P.conditional_formatting.add("E10", CellIsRule(operator="greaterThan", formula=["0"], font=Font(name="Arial", color=VINHO, bold=True)))

# ------------------------------------------------ Conferência
c = aba("Conferencia", [58, 18, 18, 12], "Conferência", "Posições usadas nas fórmulas e contas feitas por dois caminhos.")
cab(c, 4, ["Posição", "Valor"])
for i, (t, f, fm) in enumerate([("Linha do mês de começo", f"=MATCH(inicio,Precos!A{p1}:A{pn},0)", "0"), ("Coluna do estado", "=MATCH(uf,Estados!A5:A31,0)", "0"), ("Material no começo (R$ por m²)", f"=INDEX(Precos!C{p1}:AC{pn},linha,coluna)", "#,##0.00"), ("Mão de obra no começo (R$ por m²)", f"=INDEX(Precos!AD{p1}:BD{pn},linha,coluna)", "#,##0.00")]):
    por(c, f"A{5 + i}", t); por(c, f"B{5 + i}", f, fm)
cab(c, 11, ["Teste", "Caminho 1", "Caminho 2", "Situação"])
tes = [("Etapas somam 100% em material e mão de obra", f"=Etapas!B{en + 1}+Etapas!C{en + 1}", "=2"), ("A obra termina no prazo: 100% feito", f"=SUM(Mensal!E5:F{mn})", "=2"), ("A obra com atraso também termina", f"=SUM(Mensal!I5:J{mn})", "=2"), ("Custo final: causas somadas e soma dos meses", "=Painel!E9", f"=SUM(Mensal!L5:L{mn})"),
       ("Custo final: Painel e aba Estados", "=Painel!E9", "=INDEX(Estados!D5:D31,coluna)"), ("Orçado: Painel e último mês da aba Mensal", "=orcado", f"=Mensal!M{mn}"), ("Sem atraso: Mensal e aba Historico", f"=SUM(Mensal!H5:H{mn})/orcado-1", f'=IF(linha<={nh},IF(INDEX(Historico!E{h1}:E{hf},linha)=1,INDEX(Historico!B{h1}:B{hf},linha),B18),B18)')]
for i, (t, a, b) in enumerate(tes):
    n = 12 + i
    por(c, f"A{n}", t); por(c, f"B{n}", a, "#,##0.0000"); por(c, f"C{n}", b, "#,##0.0000")
    por(c, f"D{n}", f'=IF(ABS(B{n}-C{n})<0.001*MAX(1,ABS(B{n})/1000),"ok","erro")')
por(c, "A20", "Todas as conferências", negrito=True); por(c, "D20", '=IF(COUNTIF(D12:D18,"ok")=7,"ok","erro")', negrito=True)
por(P, "A21", "Conferências"); por(P, "B21", "=Conferencia!D20").alignment = Alignment(horizontal="right")

wb._sheets = [wb[n] for n in ("Painel", "Etapas", "Mensal", "Estados", "Historico", "Precos", "Conferencia")]
for ws in wb:
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight, ws.sheet_properties.pageSetUpPr.fitToPage = "landscape", 1, 0, True
wb.save(AQUI / "ObraSobPressao.xlsx")
