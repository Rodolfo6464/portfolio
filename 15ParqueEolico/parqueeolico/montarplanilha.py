"""Monta ParqueEolicoRN.xlsx com fórmulas vivas. Os dados de corte vêm do projeto 14; o resto está na aba Premissas."""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

AQUI = Path(__file__).parent
VINHO, CREME, ROSA, CINZA = "7A1F2B", "FBF6F1", "F5E6DC", "B8C2CC"
OBRA, VIDA, FIM = 2, 20, 22
C0 = 3  # primeira coluna de ano (C)
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()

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
    c.value = valor
    c.font = fonte(color=cor, bold=negrito)
    c.border = Border(bottom=fino)
    if fmt:
        c.number_format = fmt
    if fundo:
        c.fill = PatternFill("solid", fgColor=fundo)
    return c


def nome(n, ref):
    wb.defined_names[n] = DefinedName(n, attr_text=ref)


wb.remove(wb.active)
resumo = aba("Resumo", [44, 17, 17, 17, 17, 17, 17], "Parque eólico no RN: quanto corte o projeto aguenta?",
             "Escolha o cenário na célula amarela. Todo o resto recalcula. Valores reais, sem inflação, em R$ milhões quando não indicado.")

# ---------------------------------------------------------------- DadosRN
dados = aba("DadosRN", [34, 15, 15, 15, 15, 15], "Corte real das usinas do RN em 2026", "Fonte: ONS, até 27/12/2026, pelo projeto O vento jogado fora. Potência: maior disponibilidade medida no ano.")
cab(dados, 4, ["Usina ou conjunto", "Potência (MW)", "Gerado (GWh)", "Cortado (GWh)", "Parte cortada", "Fator de capacidade possível"])
usinas = [r for r in csv.DictReader(open(AQUI / "dados" / "usinas2026.csv", encoding="utf-8"), delimiter=";") if int(r["dias"]) >= 300]
for i, r in enumerate(usinas):
    n = 5 + i
    por(dados, f"A{n}", r["usina"].replace(" - ", " "))
    for col, k in zip("BCD", ("potencia", "gerado", "cortado")):
        por(dados, f"{col}{n}", round(float(r[k]), 1), "#,##0.0", "0000FF")
    por(dados, f"E{n}", f"=D{n}/(C{n}+D{n})", "0.0%")
    por(dados, f"F{n}", f"=(C{n}+D{n})*1000/(B{n}*24*{int(r['dias'])})", "0.0%")
u1, u2 = 5, 4 + len(usinas)
dados.freeze_panes = "B5"

# ---------------------------------------------------------------- Premissas
pre = aba("Premissas", [44, 16, 14, 82], "Premissas", "Azul: valor digitado, pode mudar. Preto: fórmula. Verde: vem de outra aba.")
cab(pre, 4, ["Premissa", "Valor", "Unidade", "Origem"])
EPE = "EPE, Caderno de Parâmetros de Custos do PDE 2034"
linhas = [
    ("Potência do parque", "potencia", 60, "MW", "#,##0", "Hipotética. Mantém a receita abaixo do teto do lucro presumido"),
    ("Fator de capacidade sem corte", "fatorcap", f"=MEDIAN(DadosRN!F{u1}:F{u2})", "", "0.0%", "Mediana das usinas do RN em 2026, aba DadosRN"),
    ("Preço de venda da energia", "preco", 270, "R$/MWh", "#,##0", "Hipotético: é o preço que paga o projeto quando não há corte. A aba Resumo testa outros"),
    ("Investimento", "capexkw", 5600, "R$/kW", "#,##0", EPE + ", eólica em terra, terceiro dos quatro valores de referência"),
    ("Operação e manutenção", "omkw", 110, "R$/kW ano", "#,##0", EPE),
    ("Tarifa de uso da rede", "tustkw", 90, "R$/kW ano", "#,##0", EPE + ": 56% dos R$ 160/kW ano de taxas e encargos, arredondado. Impostos são calculados à parte"),
    ("Parte financiada", "parcdiv", 0.6, "", "0%", EPE + ", estrutura de capital"),
    ("Juros da dívida, reais", "jurosdiv", 0.08, "ao ano", "0.0%", EPE),
    ("Prazo da dívida após a obra", "prazodiv", 16, "anos", "0", "Hipotético. Parcelas iguais"),
    ("Retorno exigido pelo acionista, real", "meta", 0.12, "ao ano", "0.0%", EPE + ", custo do capital próprio"),
    ("PIS e Cofins", "piscofins", 0.0365, "da receita", "0.00%", "Regime cumulativo, lucro presumido"),
    ("Lucro presumido para IRPJ", "presir", 0.08, "da receita", "0.0%", "Regra geral, sem a reforma tributária nem mudanças posteriores a 2025"),
    ("Lucro presumido para CSLL", "prescs", 0.12, "da receita", "0.0%", "Idem"),
    ("IRPJ", "aliqir", 0.15, "", "0.0%", "Mais 10% sobre o lucro presumido que passa de R$ 240 mil no ano"),
    ("Adicional de IRPJ", "adicir", 0.10, "", "0.0%", "Regra geral"),
    ("Limite anual do adicional", "limadic", 0.24, "R$ milhões", "0.00", "Regra geral"),
    ("CSLL", "aliqcs", 0.09, "", "0.0%", "Regra geral"),
    ("Anos de operação com corte", "duracao", 20, "anos", "0", "Hipotético: o corte dura a vida toda. A aba Grade testa prazos menores"),
    ("Corte depois desse prazo", "cortedepois", 0, "", "0.0%", "Hipotético: a rede é reforçada e o corte acaba"),
    ("Parte do corte ressarcida", "ressarc", 0, "", "0%", "Hipotético: nenhum ressarcimento"),
]
for i, (rot, nm, v, un, fmt, origem) in enumerate(linhas):
    n = 5 + i
    por(pre, f"A{n}", rot)
    formula = isinstance(v, str)
    por(pre, f"B{n}", v, fmt, "008000" if formula else "0000FF")
    por(pre, f"C{n}", un)
    por(pre, f"D{n}", origem)
    nome(nm, f"Premissas!$B${n}")
n = 5 + len(linhas) + 1
cab(pre, n, ["Cenário de corte", "Corte", "", "Origem"])
CEN = n + 1
cenarios = [("Sem corte", 0, "Referência"),
            ("Usina pouco cortada", f"=PERCENTILE(DadosRN!E{u1}:E{u2},0.1)", "Uma em cada dez usinas do RN perdeu menos que isso em 2026"),
            ("Média do RN", f"=SUM(DadosRN!D{u1}:D{u2})/(SUM(DadosRN!C{u1}:C{u2})+SUM(DadosRN!D{u1}:D{u2}))", "Total cortado sobre total possível em 2026"),
            ("Usina do meio", f"=MEDIAN(DadosRN!E{u1}:E{u2})", "Metade das usinas perdeu mais que isso em 2026"),
            ("Usina muito cortada", f"=PERCENTILE(DadosRN!E{u1}:E{u2},0.9)", "Uma em cada dez usinas perdeu mais que isso em 2026")]
for i, (a, b, d) in enumerate(cenarios):
    por(pre, f"A{CEN+i}", a)
    por(pre, f"B{CEN+i}", b, "0.0%", "0000FF" if b == 0 else "008000")
    por(pre, f"C{CEN+i}", None)
    por(pre, f"D{CEN+i}", d)
nome("nomescenario", f"Premissas!$A${CEN}:$A${CEN+4}")
nome("valorescenario", f"Premissas!$B${CEN}:$B${CEN+4}")
n = CEN + 6
por(pre, f"A{n}", "Corte usado no fluxo", negrito=True)
por(pre, f"B{n}", "=INDEX(valorescenario,MATCH(cenario,nomescenario,0))", "0.0%", negrito=True)
por(pre, f"D{n}", "Cenário escolhido na aba Resumo")
nome("corte", f"Premissas!$B${n}")
nome("cenario", "Resumo!$B$4")

# ---------------------------------------------------------------- Fluxo
flu = aba("Fluxo", [42, 12] + [9.5] * FIM, "Fluxo anual do cenário escolhido", "R$ milhões, valores reais. Dois anos de obra e vinte de operação.")
cab(flu, 4, ["Linha / ano", "Total"] + [str(i) for i in range(1, FIM + 1)])
F = {k: 5 + i for i, k in enumerate(["op", "poss", "pct", "cort", "entr", "recv", "ress", "rec", "pis", "ir", "cs", "om", "tust", "cfads", "capex", "fcff",
                                     "saldoi", "saque", "juros", "amort", "saldof", "fcfe", "acum", "icsd"])}
ROT = {"op": "Ano de operação", "poss": "Energia possível (GWh)", "pct": "Corte", "cort": "Energia cortada (GWh)", "entr": "Energia vendida (GWh)", "recv": "Receita de venda",
       "ress": "Ressarcimento", "rec": "Receita total", "pis": "PIS e Cofins", "ir": "IRPJ", "cs": "CSLL", "om": "Operação e manutenção", "tust": "Uso da rede",
       "cfads": "Caixa da operação", "capex": "Investimento", "fcff": "Fluxo do projeto", "saldoi": "Dívida no início", "saque": "Saque da dívida", "juros": "Juros",
       "amort": "Amortização", "saldof": "Dívida no fim", "fcfe": "Fluxo do acionista", "acum": "Fluxo do acionista acumulado", "icsd": "Cobertura da dívida (caixa / parcela)"}
G = "#,##0.0;(#,##0.0);-"
for k, r in F.items():
    forte = k in ("rec", "cfads", "fcff", "fcfe")
    por(flu, f"A{r}", ROT[k], negrito=forte, fundo=ROSA if forte else None)
    for j in range(1, FIM + 1):
        c, a = L(C0 + j - 1), L(C0 + j - 2)
        x = lambda q, col=c: f"{col}{F[q]}"
        primeiro = j == 1
        f = {
            "op": f"=MAX(0,COLUMN()-{C0 - 1}-{OBRA})",
            "poss": f"=IF({x('op')}>0,potencia*fatorcap*8.76,0)",
            "pct": f"=IF({x('op')}=0,0,IF({x('op')}<=duracao,corte,cortedepois))",
            "cort": f"={x('poss')}*{x('pct')}", "entr": f"={x('poss')}-{x('cort')}",
            "recv": f"={x('entr')}*preco/1000", "ress": f"={x('cort')}*ressarc*preco/1000", "rec": f"={x('recv')}+{x('ress')}",
            "pis": f"=-{x('rec')}*piscofins", "ir": f"=-({x('rec')}*presir*aliqir+MAX(0,{x('rec')}*presir-limadic)*adicir)", "cs": f"=-{x('rec')}*prescs*aliqcs",
            "om": f"=-IF({x('op')}>0,potencia*omkw/1000,0)", "tust": f"=-IF({x('op')}>0,potencia*tustkw/1000,0)",
            "cfads": f"=SUM({c}{F['rec']}:{c}{F['tust']})", "capex": f"=-IF({x('op')}=0,potencia*capexkw/1000/{OBRA},0)", "fcff": f"={x('cfads')}+{x('capex')}",
            "saldoi": "=0" if primeiro else f"={a}{F['saldof']}", "saque": f"=-{x('capex')}*parcdiv", "juros": f"=-{x('saldoi')}*jurosdiv",
            "amort": f"=-IF(AND({x('op')}>0,{x('op')}<=prazodiv),-PPMT(jurosdiv,{x('op')},prazodiv,potencia*capexkw/1000*parcdiv),0)",
            "saldof": f"=ROUND({x('saldoi')}+{x('saque')}+{x('amort')},9)", "fcfe": f"={x('fcff')}+{x('saque')}+{x('juros')}+{x('amort')}",
            "acum": f"={x('fcfe')}" if primeiro else f"={a}{F['acum']}+{x('fcfe')}",
            "icsd": f'=IF(AND({x("op")}>0,{x("amort")}<0),{x("cfads")}/-({x("juros")}+{x("amort")}),"")',
        }[k]
        por(flu, f"{c}{r}", f, {"op": "0;;-", "pct": "0.0%;;-", "icsd": '0.00"x"'}.get(k, G), negrito=forte, fundo=ROSA if forte else None)
    if k not in ("op", "pct", "saldoi", "saldof", "acum", "icsd"):
        por(flu, f"B{r}", f"=SUM({L(C0)}{r}:{L(C0+FIM-1)}{r})", G, negrito=forte, fundo=ROSA if forte else None)
faixa = lambda k: f"Fluxo!${L(C0)}${F[k]}:${L(C0+FIM-1)}${F[k]}"
flu.freeze_panes = "C5"

# ---------------------------------------------------------------- Grade
gra = aba("Grade", [26, 11, 11, 11, 13] + [8.5] * FIM, "Grade de sensibilidade", "Cada linha é um fluxo completo do acionista, com o corte, o preço e o prazo indicados. As matrizes da aba Resumo leem daqui.")
cab(gra, 4, ["Combinação", "Corte", "Preço", "Anos com corte", "Retorno do acionista"] + [f"Ano {i}" for i in range(1, FIM + 1)])


def linha_grade(n, rotulo, corte, preco, dur):
    por(gra, f"A{n}", rotulo)
    por(gra, f"B{n}", corte, "0.0%")
    por(gra, f"C{n}", preco, "#,##0")
    por(gra, f"D{n}", dur, "0")
    a, b = L(6), L(5 + FIM)
    por(gra, f"E{n}", f'=IF(SUM({a}{n}:{b}{n})<=0,"não recupera",IRR({a}{n}:{b}{n},0.05))', "0.0%", negrito=True).alignment = Alignment(horizontal="right")
    for j in range(1, FIM + 1):
        fc, c = L(C0 + j - 1), L(5 + j)
        q = lambda k: f"Fluxo!{fc}${F[k]}"
        rec = f"{q('poss')}*(1-IF({q('op')}<=$D{n},$B{n},cortedepois)*(1-ressarc))*$C{n}/1000"
        por(gra, f"{c}{n}", f"={rec}*(1-piscofins-presir*aliqir-prescs*aliqcs)-MAX(0,{rec}*presir-limadic)*adicir"
                            f"+{q('om')}+{q('tust')}+{q('capex')}+{q('saque')}+{q('juros')}+{q('amort')}", G)


PRECOS, PRAZOS = [240, 270, 300, 350, 400], [3, 5, 10, 15, 20]
g1 = 5
for i in range(5):
    for j, p in enumerate(PRECOS):
        linha_grade(g1 + 5 * i + j, f"=INDEX(nomescenario,{i+1})", f"=INDEX(valorescenario,{i+1})", f"=Resumo!${L(2+j)}$25", "=duracao")
g2 = g1 + 25
for i in range(5):
    for j, p in enumerate(PRAZOS):
        linha_grade(g2 + 5 * i + j, f"=INDEX(nomescenario,{i+1})", f"=INDEX(valorescenario,{i+1})", "=preco", f"=Resumo!${L(2+j)}$34")
g3 = g2 + 25  # corte máximo, para conferir
linha_grade(g3, "Corte máximo calculado", "=cortemaximo", "=preco", f"={VIDA}")
gra.freeze_panes = "F5"

# ---------------------------------------------------------------- Mensal
men = aba("Mensal", [12, 15, 15, 14, 14, 14, 14, 14, 14, 16], "Primeiro ano de operação, mês a mês", "O vento e o corte seguem o perfil real do RN em 2025, ajustado ao total do cenário. R$ milhões.")
cab(men, 4, ["Mês", "RN 2025: possível (GWh)", "RN 2025: cortado (GWh)", "Possível (GWh)", "Corte", "Vendida (GWh)", "Receita", "Custos e impostos", "Parcela da dívida", "Sobra no mês"])
op1 = L(C0 + OBRA)
for i, r in enumerate(csv.DictReader(open(AQUI / "dados" / "meses2025.csv", encoding="utf-8"), delimiter=";")):
    n = 5 + i
    por(men, f"A{n}", MESES[i])
    por(men, f"B{n}", round(float(r["possivel"]), 1), "#,##0", "0000FF")
    por(men, f"C{n}", round(float(r["cortado"]), 1), "#,##0", "0000FF")
    por(men, f"D{n}", f"=Fluxo!${op1}${F['poss']}*B{n}/SUM($B$5:$B$16)", G)
    por(men, f"E{n}", f"=Fluxo!${op1}${F['cort']}*(C{n}/SUM($C$5:$C$16))/D{n}", "0.0%;;-")
    por(men, f"F{n}", f"=D{n}*(1-E{n})", G)
    por(men, f"G{n}", f"=F{n}*preco/1000+D{n}*E{n}*ressarc*preco/1000", '#,##0.00;(#,##0.00);-')
    por(men, f"H{n}", f"=Fluxo!${op1}${F['om']}/12+Fluxo!${op1}${F['tust']}/12+(Fluxo!${op1}${F['pis']}+Fluxo!${op1}${F['ir']}+Fluxo!${op1}${F['cs']})*IF(SUM($G$5:$G$16)=0,0,G{n}/SUM($G$5:$G$16))", '#,##0.00;(#,##0.00);-')
    por(men, f"I{n}", f"=(Fluxo!${op1}${F['juros']}+Fluxo!${op1}${F['amort']})/12", '#,##0.00;(#,##0.00);-')
    por(men, f"J{n}", f"=G{n}+H{n}+I{n}", '#,##0.00;(#,##0.00);-', negrito=True)
por(men, "A17", "Ano", negrito=True, fundo=ROSA)
for col in "BCDFGHIJ":
    por(men, f"{col}17", f"=SUM({col}5:{col}16)", G, negrito=True, fundo=ROSA)
por(men, "E17", "=IF(D17=0,0,1-F17/D17)", "0.0%;;-", negrito=True, fundo=ROSA)
men.conditional_formatting.add("J5:J16", CellIsRule(operator="lessThan", formula=["0"], font=Font(name="Arial", color=VINHO, bold=True), fill=PatternFill("solid", bgColor="F2D5D9")))

# ---------------------------------------------------------------- Conferencia
con = aba("Conferencia", [66, 18, 18, 14], "Conferência", "Cada linha chega ao mesmo número por dois caminhos.")
cab(con, 4, ["Teste", "Caminho 1", "Caminho 2", "Situação"])
ult = L(C0 + FIM - 1)
# corte máximo em forma fechada: a receita anual que paga tudo e rende a meta
por(con, "A16", "Receita anual que dá exatamente o retorno exigido (R$ milhões)", negrito=True)
fluxo_sem = f"SUMPRODUCT(({faixa('om')}+{faixa('tust')}+{faixa('capex')}+{faixa('saque')}+{faixa('juros')}+{faixa('amort')})/(1+meta)^(COLUMN({faixa('op')})-{C0 - 1}))"
anuid = f"SUMPRODUCT(({faixa('op')}>0)/(1+meta)^(COLUMN({faixa('op')})-{C0 - 1}))"
por(con, "B16", f"=(-{fluxo_sem}-limadic*adicir*{anuid})/({anuid}*(1-piscofins-presir*(aliqir+adicir)-prescs*aliqcs))", "#,##0.00")
por(con, "A17", "Corte máximo, para a vida toda", negrito=True)
por(con, "B17", "=1-B16/(potencia*fatorcap*8.76*preco/1000)", "0.0%")
nome("receitaminima", "Conferencia!$B$16")
nome("cortemaximo", "Conferencia!$B$17")
sel = f"MATCH(cenario,nomescenario,0)"
testes = [
    ("Dívida no fim do último ano é zero", f"=Fluxo!{ult}{F['saldof']}", 0, "0.0000"),
    ("Amortização total é igual ao total sacado", f"=-Fluxo!B{F['amort']}", f"=Fluxo!B{F['saque']}", "#,##0.0000"),
    ("Soma dos meses é igual ao primeiro ano: receita", "=Men17", f"=Fluxo!{op1}{F['rec']}", "#,##0.0000"),
    ("Soma dos meses é igual ao primeiro ano: sobra do acionista", "=Mensal!J17", f"=Fluxo!{op1}{F['fcfe']}", "#,##0.0000"),
    ("Retorno do acionista: Fluxo contra a linha de mesmo preço da Grade", "=Resumo!B9", f"=IRR(INDEX(Grade!F{g2}:{L(5+FIM)}{g2+24},{sel}*5,0),0.05)", "0.0000%"),
    ("Corte máximo calculado leva ao retorno exigido", f"=Grade!E{g3}", "=meta", "0.0000%"),
    ("Projeto = acionista + dívida (total do fluxo)", f"=Fluxo!B{F['fcff']}", f"=Fluxo!B{F['fcfe']}-Fluxo!B{F['saque']}-Fluxo!B{F['juros']}-Fluxo!B{F['amort']}", "#,##0.0000"),
    ("Receita sem corte abaixo do teto do lucro presumido (R$ 78 milhões)", "=potencia*fatorcap*8.76*preco/1000", 78, "#,##0.0"),
]
for i, (t, a, b, fmt) in enumerate(testes):
    n = 5 + i
    por(con, f"A{n}", t)
    por(con, f"B{n}", a.replace("Men17", "Mensal!G17") if isinstance(a, str) else a, fmt)
    por(con, f"C{n}", b, fmt)
    if "teto" in t:
        s = f'=IF(B{n}<=C{n},"ok","rever")'
    elif "Retorno do acionista" in t:
        # a Grade usa os prazos do Resumo: só é comparável quando o último prazo é igual à premissa
        s = f'=IF(Resumo!F34<>duracao,"não se aplica",IF(ISNUMBER(B{n}),IF(ABS(B{n}-C{n})<0.000001,"ok","rever"),"não se aplica"))'
        con[f"C{n}"].value = f'=IFERROR({b[1:]},"não recupera")'
    else:
        s = f'=IF(ABS(B{n}-C{n})<0.000001,"ok","rever")'
    por(con, f"D{n}", s, negrito=True)
por(con, "A14", "Todas as conferências", negrito=True)
por(con, "D14", '=IF(COUNTIF(D5:D12,"rever")=0,"ok","rever")', negrito=True)

# ---------------------------------------------------------------- Resumo
por(resumo, "A4", "Cenário de corte", negrito=True)
c = por(resumo, "B4", "Média do RN", cor="0000FF", negrito=True, fundo="FFFF00")
resumo.merge_cells("B4:C4")
dv = DataValidation(type="list", formula1="=nomescenario", allow_blank=False)
resumo.add_data_validation(dv)
dv.add("B4")
cab(resumo, 6, ["Resultado do cenário escolhido", "Valor"])
txt = f'"não recupera"'
itens = [("Corte de energia", "=corte", "0.0%"),
         ("Retorno do projeto, real ao ano", f"=IF(SUM({faixa('fcff')})<=0,{txt},IRR({faixa('fcff')},0.05))", "0.0%"),
         ("Retorno do acionista, real ao ano", f"=IF(SUM({faixa('fcfe')})<=0,{txt},IRR({faixa('fcfe')},0.05))", "0.0%"),
         ("Valor presente para o acionista (R$ milhões)", f"=SUMPRODUCT({faixa('fcfe')}/(1+meta)^(COLUMN({faixa('op')})-{C0 - 1}))", "#,##0.0;(#,##0.0);-"),
         ("Menor cobertura da dívida em um ano", f"=MIN({faixa('icsd')})", '0.00"x"'),
         ("Meses do primeiro ano sem caixa para a parcela", '=COUNTIF(Mensal!J5:J16,"<0")', "0"),
         ("Conferências", "=Conferencia!D14", None)]
for i, (a, b, f) in enumerate(itens):
    por(resumo, f"A{7+i}", a)
    por(resumo, f"B{7+i}", b, f, negrito=True).alignment = Alignment(horizontal="right")
cab(resumo, 6, ["O que o projeto aguenta", "", "", "Valor"], 4)
resumo["D6"].alignment = Alignment(horizontal="left")
for i, (a, b, f) in enumerate([("Corte máximo para render o exigido", "=cortemaximo", "0.0%"),
                               ("Retorno exigido pelo acionista", "=meta", "0.0%"),
                               ("Investimento (R$ milhões)", "=potencia*capexkw/1000", "#,##0"),
                               ("Preço de venda (R$/MWh)", "=preco", "#,##0")]):
    por(resumo, f"D{7+i}", a)
    por(resumo, f"E{7+i}", None), por(resumo, f"F{7+i}", None)
    por(resumo, f"G{7+i}", b, f, negrito=True)

cab(resumo, 15, ["Os cinco cenários", "Corte", "Retorno do acionista", "Preço para render o exigido (R$/MWh)"])
resumo.row_dimensions[15].height = 42
for i in range(5):
    n = 16 + i
    por(resumo, f"A{n}", f"=INDEX(nomescenario,{i+1})")
    por(resumo, f"B{n}", f"=INDEX(valorescenario,{i+1})", "0.0%")
    por(resumo, f"C{n}", f"=Grade!E{g2+5*i+4}", "0.0%", negrito=True)
    resumo[f"C{n}"].alignment = Alignment(horizontal="right")
    por(resumo, f"D{n}", f"=receitaminima*1000/(potencia*fatorcap*8.76*(1-B{n}))", "#,##0")
por(resumo, "A21", "O corte vale pelo prazo da última coluna da segunda matriz (20 anos). O preço da última coluna supõe corte na vida toda.", cor="6B5650")


def matriz(lin, titulo, eixo, base, fmt):
    por(resumo, f"A{lin}", titulo, negrito=True, cor=VINHO)
    cab(resumo, lin + 1, ["Retorno do acionista"] + [None] * 5)
    for j, v in enumerate(eixo):
        c = resumo.cell(lin + 1, 2 + j, v)
        c.number_format, c.font = fmt, fonte(bold=True, color="FFFFFF")
    for i in range(5):
        n = lin + 2 + i
        por(resumo, f"A{n}", f"=INDEX(nomescenario,{i+1})")
        for j in range(5):
            c = por(resumo, f"{L(2+j)}{n}", f"=Grade!E{base+5*i+j}", "0.0%")
            c.alignment = Alignment(horizontal="right")
    area = f"B{lin+2}:F{lin+6}"
    resumo.conditional_formatting.add(area, CellIsRule(operator="equal", formula=['"não recupera"'], font=Font(name="Arial", color="FFFFFF"), fill=PatternFill("solid", bgColor=VINHO), stopIfTrue=True))
    resumo.conditional_formatting.add(area, CellIsRule(operator="lessThan", formula=["meta"], fill=PatternFill("solid", bgColor="F2D5D9")))
    resumo.conditional_formatting.add(area, CellIsRule(operator="greaterThanOrEqual", formula=["meta"], fill=PatternFill("solid", bgColor="DDEBDD")))


matriz(24, "E se o preço de venda for outro? (R$/MWh)", PRECOS, g1, "#,##0")
matriz(33, "E se o corte durar menos? (anos de operação com corte)", PRAZOS, g2, "0")
por(resumo, "A41", "Verde: rende o exigido ou mais. Rosa: rende menos. Vinho: o acionista não recupera o que pôs.", cor="6B5650")


def ajustar(ch, titulo, y):
    ch.title, ch.roundedCorners, ch.height, ch.width = titulo, False, 7.5, 15.5
    ch.title.overlay = False
    ch.x_axis.delete = ch.y_axis.delete = False
    ch.y_axis.title = None
    ch.y_axis.number_format = y
    ch.y_axis.majorGridlines.spPr = None


b = BarChart()
b.add_data(Reference(men, min_col=10, min_row=4, max_row=16), titles_from_data=True)
b.set_categories(Reference(men, min_col=1, min_row=5, max_row=16))
ajustar(b, "Sobra por mês, primeiro ano (R$ mi)", "0.0")
b.legend = None
b.x_axis.tickLblPos = "low"
b.series[0].graphicalProperties.solidFill = VINHO
b.series[0].invertIfNegative = False
b.gapWidth = 50
resumo.add_chart(b, "A44")
l = LineChart()
l.add_data(Reference(flu, min_col=C0, max_col=C0 + FIM - 1, min_row=F["acum"]), titles_from_data=False, from_rows=True)
l.set_categories(Reference(flu, min_col=C0, max_col=C0 + FIM - 1, min_row=4))
ajustar(l, "Caixa acumulado do acionista (R$ mi)", "0")
l.legend = None
l.x_axis.tickLblPos = "low"
l.series[0].graphicalProperties.line.solidFill = VINHO
l.series[0].smooth = False
resumo.add_chart(l, "D44")

wb._sheets = [wb[n] for n in ("Resumo", "Premissas", "Fluxo", "Mensal", "Grade", "DadosRN", "Conferencia")]
for ws in wb:
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.sheet_properties.tabColor = VINHO if ws.title in ("Resumo", "Premissas") else CINZA
wb.active = 0
wb.properties.creator = "Rodolfo Ribeiro"
wb.save(AQUI / "ParqueEolicoRN.xlsx")
