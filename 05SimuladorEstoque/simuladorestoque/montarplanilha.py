"""Monta SimuladorEstoqueQuarzela.xlsx a partir de dados/*.pkl."""
import sys, pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles.differential import DifferentialStyle
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.utils import get_column_letter as L

D = sys.argv[1] if len(sys.argv) > 1 else "dados"
OUT = sys.argv[2] if len(sys.argv) > 2 else "SimuladorEstoqueQuarzela.xlsx"
prod = pd.read_pickle(f"{D}/prod.pkl"); forn = pd.read_pickle(f"{D}/forn.pkl")
vm = pd.read_pickle(f"{D}/vm.pkl"); cm = pd.read_pickle(f"{D}/cm.pkl"); est = pd.read_pickle(f"{D}/est.pkl")
log = pd.read_csv(f"{D}/logqualidade.csv", sep=";")
N = len(prod); R0 = 2; R1 = R0 + N - 1

F = "Arial"
f_base = Font(name=F, size=10); f_b = Font(name=F, size=10, bold=True)
f_h = Font(name=F, size=10, bold=True, color="FFFFFF"); f_t = Font(name=F, size=14, bold=True, color="1F3A5F")
f_in = Font(name=F, size=10, color="0000FF", bold=True); f_kpi = Font(name=F, size=16, bold=True, color="1F3A5F")
f_lnk = Font(name=F, size=10, color="008000")
fill_h = PatternFill("solid", fgColor="1F3A5F"); fill_in = PatternFill("solid", fgColor="FFFF00")
fill_k = PatternFill("solid", fgColor="EEF2F7")
thin = Side(style="thin", color="BFC7D5"); box = Border(left=thin, right=thin, top=thin, bottom=thin)
RS = '\\R$ #,##0;-\\R$ #,##0;"-"'; INT = '#,##0;-#,##0;"-"'; PCT = '0.0%;-0.0%;"-"'; DEC = '#,##0.0;-#,##0.0;"-"'

wb = Workbook()
def sheet(name, first=False):
    ws = wb.active if first else wb.create_sheet(name)
    ws.title = name; ws.sheet_view.showGridLines = False
    return ws
def hdr(ws, row, cols, start=1):
    for j, c in enumerate(cols):
        x = ws.cell(row, start + j, c); x.font = f_h; x.fill = fill_h
        x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); x.border = box
def name(n, ref):
    wb.defined_names[n] = DefinedName(n, attr_text=ref)
def inp(ws, ref, v, fmt=None):
    c = ws[ref]; c.value = v; c.font = f_in; c.fill = fill_in; c.border = box
    if fmt: c.number_format = fmt

pn = sheet("Painel", True); sm = sheet("Simulador"); ce = sheet("Cenarios"); pr = sheet("Produtos")
vs = sheet("Vendas"); co = sheet("Compras"); es = sheet("Estoque"); fo = sheet("Fornecedores"); qa = sheet("Qualidade"); li = sheet("Listas")

# ---------------- Listas ----------------
cats = sorted(prod.categoria.unique())
li["A1"] = "Categoria"; li["B1"] = "Classe"; li["C1"] = "XYZ"
for i, c in enumerate(["Todas"] + cats): li.cell(2 + i, 1, c)
for i, c in enumerate(["Todas", "A", "B", "C"]): li.cell(2 + i, 2, c)
for i, c in enumerate(["X", "Y", "Z"]): li.cell(2 + i, 3, c)
hdr(li, 1, ["Categoria", "Classe", "XYZ"])
li.sheet_state = "hidden"

# ---------------- Simulador (premissas) ----------------
sm["A1"] = "Simulador"; sm["A1"].font = f_t
hdr(sm, 3, ["Parâmetro", "Valor"])
params = [("Data de referência", pd.Timestamp("2026-10-31").to_pydatetime(), "dd/mm/yyyy", "pdata"),
          ("Nível de serviço", 0.95, "0.0%", "pns"),
          ("Cobertura alvo A (dias)", 30, INT, "pcovA"),
          ("Cobertura alvo B (dias)", 45, INT, "pcovB"),
          ("Cobertura alvo C (dias)", 60, INT, "pcovC"),
          ("Multiplicador de prazo", 1.0, "0%", "plt"),
          ("Corte ABC: A até", 0.80, "0%", "pcA"),
          ("Corte ABC: B até", 0.95, "0%", "pcB"),
          ("Corte XYZ: X até CV", 0.25, "0.00", "pcX"),
          ("Corte XYZ: Y até CV", 0.50, "0.00", "pcY"),
          ("Itens no ranking", 15, INT, "ptopn")]
for i, (lab, v, fmt, nm) in enumerate(params):
    r = 4 + i
    sm.cell(r, 1, lab).font = f_base; sm.cell(r, 1).border = box
    inp(sm, f"B{r}", v, fmt); name(nm, f"Simulador!$B${r}")
sm["A16"] = "z"; sm["B16"] = "=NORMSINV(pns)"; sm["B16"].number_format = "0.000"; name("pz", "Simulador!$B$16")
for r in (16,):
    sm.cell(r, 1).font = f_base; sm.cell(r, 1).border = box; sm.cell(r, 2).border = box
dv_p = DataValidation(type="decimal", operator="between", formula1="0.5", formula2="0.999", allow_blank=False); sm.add_data_validation(dv_p); dv_p.add("B5")
dv_c = DataValidation(type="whole", operator="between", formula1="1", formula2="365"); sm.add_data_validation(dv_c); dv_c.add("B6:B8")
dv_n = DataValidation(type="whole", operator="between", formula1="1", formula2="40"); sm.add_data_validation(dv_n); dv_n.add("B14")

hdr(sm, 18, ["Resultado", "Valor"])
outs = [("Caixa liberado", "=SUMPRODUCT(rinc,rexcv)", RS),
        ("Itens em excesso", '=SUMPRODUCT(rinc,--(rexcv>0))', INT),
        ("Itens com risco de ruptura", "=SUMPRODUCT(rinc,rrup)", INT),
        ("Itens abaixo do ponto de pedido", "=SUMPRODUCT(rinc,rabpp)", INT),
        ("Risco de vencimento", "=SUMPRODUCT(rinc,rvencv)", RS),
        ("Estoque após ajuste", "=SUMPRODUCT(rinc,restv)-B19", RS)]
for i, (lab, f, fmt) in enumerate(outs):
    r = 19 + i
    sm.cell(r, 1, lab).font = f_base; sm.cell(r, 1).border = box
    c = sm.cell(r, 2, f); c.number_format = fmt; c.font = f_b; c.border = box
sm["A26"] = "Filtro"; sm["A26"].font = f_b
sm["B26"] = '=Painel!C4&" | "&Painel!C5'; sm["B26"].font = f_lnk

# ranking não comprar
cols_rk = ["#", "Código", "Produto", "Categoria", "ABC XYZ", "Estoque (un)", "Alvo (un)", "Excesso (un)", "Excesso", "Cobertura (dias)"]
hdr(sm, 3, cols_rk, start=4)
src = {"Código": "A", "Produto": "B", "Categoria": "C", "ABC XYZ": "R", "Estoque (un)": "G", "Alvo (un)": "Z",
       "Excesso (un)": "AA", "Excesso": "AB", "Cobertura (dias)": "U"}
fmt_rk = {"Estoque (un)": INT, "Alvo (un)": INT, "Excesso (un)": INT, "Excesso": RS, "Cobertura (dias)": INT}
for k in range(1, 41):
    r = 3 + k
    sm.cell(r, 4, k)
    sm.cell(r, 15, f'=IF(D{r}>ptopn,"",IFERROR(MATCH(LARGE(rrank,D{r}),rrank,0),""))')
    for j, c in enumerate(cols_rk[1:]):
        col = 5 + j
        f = f'=IF($O{r}="","",IF(INDEX(rrank,$O{r})<0.001,"",INDEX(Produtos!${src[c]}${R0}:${src[c]}${R1},$O{r})))'
        x = sm.cell(r, col, f); x.font = f_base
        if c in fmt_rk: x.number_format = fmt_rk[c]
    sm.cell(r, 4).font = f_base
    sm.cell(r, 4).number_format = INT
sm.conditional_formatting.add("D4:M43", FormulaRule(formula=['$E4<>""'], border=box))
sm.conditional_formatting.add("D4:D43", FormulaRule(formula=['$E4=""'], font=Font(color="FFFFFF")))
sm.column_dimensions["O"].hidden = True
for col, w in zip("ABCDEFGHIJKLM", [30, 16, 2, 5, 9, 22, 14, 9, 12, 11, 12, 14, 12]): sm.column_dimensions[col].width = w

# ---------------- Fornecedores ----------------
hdr(fo, 1, ["Código", "Fornecedor", "Prazo (dias)"])
for i, rw in enumerate(forn.itertuples(), 2):
    fo.cell(i, 1, rw.cod_fornecedor); fo.cell(i, 2, rw.fornecedor); fo.cell(i, 3, int(rw.prazo_reposicao_dias))
nf = 1 + len(forn)
for col, w in zip("ABC", [10, 18, 12]): fo.column_dimensions[col].width = w

# ---------------- Vendas / Compras ----------------
meses = [f"{c[5:7]}/{c[:4]}" for c in vm.columns]
for ws, df in ((vs, vm), (co, cm)):
    hdr(ws, 1, ["Código"] + meses)
    for i, (cod, row) in enumerate(df.iterrows(), 2):
        ws.cell(i, 1, cod)
        for j, v in enumerate(row.values, 2): ws.cell(i, j, int(v))
    ws.cell(R1 + 1, 1, "Total").font = f_b
    for j in range(2, 26):
        c = ws.cell(R1 + 1, j, f"=SUM({L(j)}{R0}:{L(j)}{R1})"); c.font = f_b; c.number_format = INT
    ws.freeze_panes = "B2"; ws.column_dimensions["A"].width = 10

# ---------------- Estoque ----------------
hdr(es, 1, ["Código", "Saldo inicial", "Saldo atual", "Validade do lote", "Saldo calculado", "Diferença"])
for i, rw in enumerate(est.itertuples(), 2):
    es.cell(i, 1, rw.cod_produto); es.cell(i, 2, int(rw.saldo_inicial)); es.cell(i, 3, int(rw.saldo_atual))
    c = es.cell(i, 4, pd.Timestamp(rw.data_validade_lote).to_pydatetime()); c.number_format = "dd/mm/yyyy"
    es.cell(i, 5, f"=B{i}+SUM(Compras!B{i}:Y{i})-SUM(Vendas!B{i}:Y{i})")
    es.cell(i, 6, f"=C{i}-E{i}")
es.freeze_panes = "B2"
for col, w in zip("ABCDEF", [10, 12, 12, 14, 14, 10]): es.column_dimensions[col].width = w

# ---------------- Produtos (cálculo) ----------------
pc = ["Código", "Produto", "Categoria", "Fornecedor", "Prazo (dias)", "Custo unit.", "Estoque (un)", "Vendas 12m (un)",
      "Demanda diária", "Desvio mensal", "CV", "Valor vendido 12m", "% acumulado", "ABC", "XYZ", "Incluir",
      "Validade (dias)", "ABC XYZ", "Desvio diário", "Valor em estoque", "Cobertura (dias)", "Cobertura alvo", "Estoque segurança",
      "Ponto de pedido", "Ranking", "Alvo (un)", "Excesso (un)", "Excesso", "Risco ruptura", "Abaixo PP",
      "Vencimento (un)", "Vencimento"]
hdr(pr, 1, pc)
for i, rw in enumerate(prod.itertuples(), 2):
    r = i
    pr.cell(r, 1, rw.cod_produto); pr.cell(r, 2, rw.produto); pr.cell(r, 3, rw.categoria); pr.cell(r, 4, rw.cod_fornecedor)
    pr.cell(r, 6, float(rw.custo))
    pr.cell(r, 5, f"=INDEX(Fornecedores!$C$2:$C${nf},MATCH(D{r},Fornecedores!$A$2:$A${nf},0))*plt")
    pr.cell(r, 7, f"=INDEX(Estoque!$C${R0}:$C${R1},MATCH(A{r},Estoque!$A${R0}:$A${R1},0))")
    pr.cell(r, 8, f"=SUM(Vendas!N{r}:Y{r})")
    pr.cell(r, 9, f"=H{r}/365")
    pr.cell(r, 10, f"=STDEVP(Vendas!N{r}:Y{r})")
    pr.cell(r, 11, f"=IF(H{r}=0,9.99,J{r}/(H{r}/12))")
    pr.cell(r, 12, f"=H{r}*F{r}")
    pr.cell(r, 13, f"=IF(L{r}=0,1,SUMIF($L${R0}:$L${R1},\">=\"&L{r})/SUM($L${R0}:$L${R1}))")
    pr.cell(r, 14, f'=IF(L{r}=0,"C",IF(M{r}<=pcA,"A",IF(M{r}<=pcB,"B","C")))')
    pr.cell(r, 15, f'=IF(K{r}<=pcX,"X",IF(K{r}<=pcY,"Y","Z"))')
    pr.cell(r, 16, f'=IF(AND(OR(Painel!$C$4="Todas",C{r}=Painel!$C$4),OR(Painel!$C$5="Todas",N{r}=Painel!$C$5)),1,0)')
    pr.cell(r, 17, f"=INDEX(Estoque!$D${R0}:$D${R1},MATCH(A{r},Estoque!$A${R0}:$A${R1},0))-pdata")
    pr.cell(r, 18, f"=N{r}&O{r}")
    pr.cell(r, 19, f"=J{r}/SQRT(30)")
    pr.cell(r, 20, f"=G{r}*F{r}")
    pr.cell(r, 21, f"=IF(I{r}=0,999,G{r}/I{r})")
    pr.cell(r, 22, f'=IF(N{r}="A",pcovA,IF(N{r}="B",pcovB,pcovC))')
    pr.cell(r, 23, f"=pz*S{r}*SQRT(E{r})")
    pr.cell(r, 24, f"=I{r}*E{r}+W{r}")
    pr.cell(r, 25, f"=AB{r}*P{r}+ROW()/1000000000")
    pr.cell(r, 26, f"=I{r}*V{r}+W{r}")
    pr.cell(r, 27, f"=MAX(0,G{r}-Z{r})")
    pr.cell(r, 28, f"=AA{r}*F{r}")
    pr.cell(r, 29, f"=IF(V{r}<E{r},1,0)")
    pr.cell(r, 30, f"=IF(G{r}<X{r},1,0)")
    pr.cell(r, 31, f"=MAX(0,G{r}-I{r}*MAX(0,Q{r}))")
    pr.cell(r, 32, f"=AE{r}*F{r}")
fm = {6: '#,##0.00', 7: INT, 8: INT, 9: "0.00", 10: DEC, 11: "0.00", 12: RS, 13: PCT, 17: INT, 19: "0.00", 20: RS,
      21: INT, 22: INT, 23: INT, 24: INT, 25: "0", 26: INT, 27: INT, 28: RS, 31: INT, 32: RS, 5: INT}
for r in range(R0, R1 + 1):
    for c in range(1, len(pc) + 1):
        x = pr.cell(r, c); x.font = f_base
        if c in fm: x.number_format = fm[c]
pr.freeze_panes = "C2"; pr.auto_filter.ref = f"A1:{L(len(pc))}{R1}"
for c in range(1, len(pc) + 1): pr.column_dimensions[L(c)].width = 11
pr.column_dimensions["B"].width = 22; pr.column_dimensions["C"].width = 14; pr.column_dimensions["Y"].hidden = True
pr.row_dimensions[1].height = 30
rng_names = {"rinc": "P", "rexcv": "AB", "rrup": "AC", "rabpp": "AD", "rvencv": "AF", "restv": "T",
             "rrank": "Y", "rcat": "C", "rabc": "N", "rxyz": "O", "rest": "G", "rd": "I", "rss": "W",
             "rcusto": "F", "rlt": "E", "rcob": "U", "rvend": "H"}
for nm, c in rng_names.items(): name(nm, f"Produtos!${c}${R0}:${c}${R1}")

# ---------------- Cenarios ----------------
ce["A1"] = "Cenários de cobertura alvo"; ce["A1"].font = f_t
hdr(ce, 3, ["Cobertura (dias)", "Caixa liberado", "% do estoque", "Itens em excesso", "Itens com risco de ruptura", "Estoque após ajuste"])
for k, cov in enumerate([15, 30, 45, 60, 75, 90, 105, 120]):
    r = 4 + k
    inp(ce, f"A{r}", cov, INT)
    exc = f"(rest-rd*A{r}-rss)"
    ce[f"B{r}"] = f"=SUMPRODUCT(rinc,({exc}>0)*{exc},rcusto)"
    ce[f"C{r}"] = f"=IF(Painel!$B$9=0,0,B{r}/Painel!$B$9)"
    ce[f"D{r}"] = f"=SUMPRODUCT(rinc,--({exc}>0))"
    ce[f"E{r}"] = f"=SUMPRODUCT(rinc,--(A{r}<rlt))"
    ce[f"F{r}"] = f"=Painel!$B$9-B{r}"
    for c, fmt in zip("BCDEF", [RS, PCT, INT, INT, RS]):
        ce[f"{c}{r}"].number_format = fmt; ce[f"{c}{r}"].font = f_base; ce[f"{c}{r}"].border = box
r = 12
ce[f"A{r}"] = "Atual"; ce[f"A{r}"].font = f_b
ce[f"B{r}"] = "=Simulador!B19"; ce[f"C{r}"] = f"=IF(Painel!$B$9=0,0,B{r}/Painel!$B$9)"; ce[f"D{r}"] = "=Simulador!B20"
ce[f"E{r}"] = "=Simulador!B21"; ce[f"F{r}"] = "=Simulador!B24"
for c, fmt in zip("ABCDEF", [INT, RS, PCT, INT, INT, RS]):
    ce[f"{c}{r}"].number_format = fmt; ce[f"{c}{r}"].border = box
    if c != "A": ce[f"{c}{r}"].font = f_lnk
for col, w in zip("ABCDEF", [16, 16, 12, 14, 16, 18]): ce.column_dimensions[col].width = w

def grafico(ws_dst, anchor, w=18, h=8.5):
    b = BarChart(); b.type = "col"; b.title = "Caixa liberado x risco de ruptura por cobertura alvo (dias)"
    b.add_data(Reference(ce, min_col=2, min_row=3, max_row=11), titles_from_data=True)
    b.set_categories(Reference(ce, min_col=1, min_row=4, max_row=11))
    b.y_axis.title = "R$"; b.y_axis.majorGridlines = None
    b.y_axis.number_format = '#,##0'; b.series[0].graphicalProperties.solidFill = "2A78D6"; b.series[0].invertIfNegative = False
    ln = LineChart(); ln.add_data(Reference(ce, min_col=5, min_row=3, max_row=11), titles_from_data=True)
    ln.y_axis.axId = 200; ln.y_axis.title = "Itens"; ln.y_axis.crosses = "max"
    ln.series[0].graphicalProperties.line.solidFill = "EB6834"; ln.series[0].graphicalProperties.line.width = 28000; ln.series[0].smooth = False
    for ax in (b.x_axis, b.y_axis, ln.y_axis): ax.delete = False
    b += ln; b.legend.position = "b"; b.width = w; b.height = h
    ws_dst.add_chart(b, anchor)
grafico(ce, "H3")

# ---------------- Painel ----------------
pn["A1"] = "Quarzela Distribuidora | Estoque parado"; pn["A1"].font = f_t
pn["A2"] = '="Base: "&TEXT(pdata,"dd/mm/yyyy")&" | Itens: "&SUMPRODUCT(rinc)'; pn["A2"].font = Font(name=F, size=9, color="666666")
pn["B4"] = "Categoria"; pn["B5"] = "Classe ABC"
for ref in ("B4", "B5"): pn[ref].font = f_b
inp(pn, "C4", "Todas"); inp(pn, "C5", "Todas")
dv1 = DataValidation(type="list", formula1=f"=Listas!$A$2:$A${2 + len(cats)}", allow_blank=False)
dv2 = DataValidation(type="list", formula1="=Listas!$B$2:$B$5", allow_blank=False)
pn.add_data_validation(dv1); pn.add_data_validation(dv2); dv1.add("C4"); dv2.add("C5")
kpis = [("Estoque total", "=SUMPRODUCT(rinc,restv)", RS),
        ("Capital parado", "=Simulador!B19", RS),
        ("% parado", "=IF(B9=0,0,B10/B9)", PCT),
        ("Cobertura média (dias)", "=IFERROR(SUMPRODUCT(rinc,rest,rcusto)/SUMPRODUCT(rinc,rd,rcusto),0)", INT),
        ("Itens com risco de ruptura", "=Simulador!B21", INT),
        ("Itens abaixo do ponto de pedido", "=Simulador!B22", INT),
        ("Risco de vencimento", "=Simulador!B23", RS)]
hdr(pn, 8, ["Indicador", "Valor"])
for i, (lab, f, fmt) in enumerate(kpis):
    r = 9 + i
    pn.cell(r, 1, lab).font = f_b; pn.cell(r, 1).fill = fill_k; pn.cell(r, 1).border = box
    c = pn.cell(r, 2, f); c.number_format = fmt; c.font = f_kpi; c.fill = fill_k; c.border = box
    c.alignment = Alignment(horizontal="right")
    pn.row_dimensions[r].height = 24
# matriz ABC x XYZ
pn["D8"] = "Capital parado"; hdr(pn, 8, ["Capital parado", "X", "Y", "Z", "Total"], start=4)
for i, a in enumerate("ABC"):
    r = 9 + i
    pn.cell(r, 4, a).font = f_b; pn.cell(r, 4).border = box; pn.cell(r, 4).alignment = Alignment(horizontal="center")
    for j, x in enumerate("XYZ"):
        c = pn.cell(r, 5 + j, f'=SUMPRODUCT(rinc,rexcv,(rabc="{a}")*(rxyz="{x}"))'); c.number_format = RS; c.border = box; c.font = f_base
    c = pn.cell(r, 8, f"=SUM(E{r}:G{r})"); c.number_format = RS; c.font = f_b; c.border = box
pn.cell(12, 4, "Total").font = f_b; pn.cell(12, 4).border = box
for j in range(5, 9):
    c = pn.cell(12, j, f"=SUM({L(j)}9:{L(j)}11)"); c.number_format = RS; c.font = f_b; c.border = box
hdr(pn, 14, ["Itens", "X", "Y", "Z", "Total"], start=4)
for i, a in enumerate("ABC"):
    r = 15 + i
    pn.cell(r, 4, a).font = f_b; pn.cell(r, 4).border = box; pn.cell(r, 4).alignment = Alignment(horizontal="center")
    for j, x in enumerate("XYZ"):
        c = pn.cell(r, 5 + j, f'=SUMPRODUCT(rinc,(rabc="{a}")*(rxyz="{x}"))'); c.number_format = INT; c.border = box; c.font = f_base
    c = pn.cell(r, 8, f"=SUM(E{r}:G{r})"); c.number_format = INT; c.font = f_b; c.border = box
pn.conditional_formatting.add("E9:G11", CellIsRule(operator="greaterThan", formula=["0.1*$H$12"],
                              font=Font(color="9C0006", bold=True), fill=PatternFill(bgColor="FFC7CE")))
# por categoria
hdr(pn, 19, ["Categoria", "Estoque", "Capital parado", "% parado", "Risco vencimento"], start=4)
for i, c in enumerate(cats):
    r = 20 + i
    pn.cell(r, 4, c).font = f_base
    pn.cell(r, 5, f'=SUMPRODUCT(rinc,restv,--(rcat=D{r}))')
    pn.cell(r, 6, f'=SUMPRODUCT(rinc,rexcv,--(rcat=D{r}))')
    pn.cell(r, 7, f"=IF(E{r}=0,0,F{r}/E{r})")
    pn.cell(r, 8, f'=SUMPRODUCT(rinc,rvencv,--(rcat=D{r}))')
    for col, fmt in zip(range(4, 9), [None, RS, RS, PCT, RS]):
        x = pn.cell(r, col); x.border = box
        if fmt: x.number_format = fmt; x.font = f_base
pn.conditional_formatting.add(f"G20:G{19 + len(cats)}", CellIsRule(operator="greaterThan", formula=["$B$11"],
                              font=Font(color="9C0006", bold=True), fill=PatternFill(bgColor="FFC7CE")))
grafico(pn, "J3", 17, 8)
for col, w in zip("ABCDEFGH", [30, 18, 12, 16, 15, 15, 15, 15]): pn.column_dimensions[col].width = w

# ---------------- Qualidade ----------------
qa["A1"] = "Qualidade dos dados"; qa["A1"].font = f_t
hdr(qa, 3, ["Tabela", "Problema", "Linhas", "Tratamento"])
for i, rw in enumerate(log.itertuples(), 4):
    for j, v in enumerate([rw.tabela, rw.problema, int(rw.linhas), rw.tratamento], 1):
        qa.cell(i, j, v).font = f_base; qa.cell(i, j).border = box
rr = 4 + len(log) + 1
hdr(qa, rr, ["Conferência", "Base limpa", "Painel", "Diferença"])
vend_total = int(vm.values.sum()); est_total = float((est.saldo_atual.values * prod.custo.values).sum())
checks = [("Vendas 24m (un)", vend_total, "=SUM(Vendas!B" + str(R1 + 1) + ":Y" + str(R1 + 1) + ")", INT),
          ("Estoque (R$)", round(est_total, 2), '=SUMPRODUCT(restv)', RS),
          ("Itens", N, "=COUNTA(rcat)", INT),
          ("Saldo atual x movimento (un)", 0, f"=SUMPRODUCT(ABS(Estoque!F{R0}:F{R1}))", INT),
          ("Saldos negativos", 0, f'=COUNTIF(Estoque!C{R0}:C{R1},"<0")', INT)]
for k, (lab, base, f, fmt) in enumerate(checks):
    r = rr + 1 + k
    qa.cell(r, 1, lab); qa.cell(r, 2, base); qa.cell(r, 3, f); qa.cell(r, 4, f"=ROUND(C{r}-B{r},2)")
    for c in range(1, 5):
        x = qa.cell(r, c); x.border = box; x.font = f_base
        if c > 1: x.number_format = fmt
rt = rr + 1 + len(checks)
qa.cell(rt, 1, "Status").font = f_b
qa.cell(rt, 4, f'=IF(SUMPRODUCT(ABS(D{rr + 1}:D{rt - 1}))=0,"OK","Verificar")').font = f_b
qa.conditional_formatting.add(f"D{rt}", CellIsRule(operator="equal", formula=['"OK"'], font=Font(color="006100", bold=True), fill=PatternFill(bgColor="C6EFCE")))
qa.conditional_formatting.add(f"D{rt}", CellIsRule(operator="notEqual", formula=['"OK"'], font=Font(color="9C0006", bold=True), fill=PatternFill(bgColor="FFC7CE")))
for col, w in zip("ABCD", [28, 32, 14, 40]): qa.column_dimensions[col].width = w

for ws in wb.worksheets:
    for row in ws.iter_rows():
        for c in row:
            if c.font.name != F: c.font = Font(name=F, size=c.font.size or 10, bold=c.font.b, color=c.font.color)
for ws in (pn, sm, ce, qa):
    ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(OUT); print("ok", OUT)
