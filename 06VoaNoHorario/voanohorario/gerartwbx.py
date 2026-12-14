"""Gera Voanohorario.twbx (twb + extrato Hyper). Uso: python gerartwbx.py <voos.hyper> <saida.twbx>"""
import sys, zipfile
from xml.sax.saxutils import escape, quoteattr

HYPER, OUT = sys.argv[1], sys.argv[2]
DS = "federated.0voosanac"
AEROS = ['NAT', 'GRU', 'CGH', 'GIG', 'BSB', 'CNF', 'VCP', 'REC', 'SSA', 'SDU', 'POA', 'CWB', 'FOR', 'FLN', 'BEL', 'VIX', 'GYN',
         'MAO', 'MCZ', 'CGB', 'IGU', 'BPS', 'NVT', 'SLZ', 'JPA', 'UDI', 'CGR', 'AJU', 'SJP', 'THE', 'RAO', 'MGF', 'LDB', 'PMW',
         'IOS', 'XAP', 'JDO', 'MCP', 'JOI', 'STM']

# ---------------- campos ----------------
BASE = [  # nome, tipo tableau, papel, tipo, extras
    ("data", "date", "dimension", "ordinal", ""), ("mes", "date", "dimension", "ordinal", ""),
    ("partida_prevista", "datetime", "dimension", "ordinal", ""), ("hora_prevista", "integer", "dimension", "ordinal", ""),
    ("dia_semana_n", "integer", "dimension", "ordinal", ""), ("dia_semana", "string", "dimension", "nominal", ""),
    ("cia", "string", "dimension", "nominal", ""), ("companhia", "string", "dimension", "nominal", ""),
    ("voo", "string", "dimension", "nominal", ""), ("linha", "string", "dimension", "nominal", ""),
    ("origem", "string", "dimension", "nominal", ""), ("orig_iata", "string", "dimension", "nominal", ""),
    ("orig_cidade", "string", "dimension", "nominal", ""), ("orig_uf", "string", "dimension", "nominal", ""),
    ("orig_pais", "string", "dimension", "nominal", ""),
    ("orig_lat", "real", "measure", "quantitative", " semantic-role='[Geographical].[Latitude]'"),
    ("orig_lon", "real", "measure", "quantitative", " semantic-role='[Geographical].[Longitude]'"),
    ("destino", "string", "dimension", "nominal", ""), ("dest_iata", "string", "dimension", "nominal", ""),
    ("dest_cidade", "string", "dimension", "nominal", ""), ("dest_uf", "string", "dimension", "nominal", ""),
    ("dest_pais", "string", "dimension", "nominal", ""),
    ("dest_lat", "real", "measure", "quantitative", " semantic-role='[Geographical].[Latitude]'"),
    ("dest_lon", "real", "measure", "quantitative", " semantic-role='[Geographical].[Longitude]'"),
    ("rota", "string", "dimension", "nominal", ""),
    ("realizado", "integer", "measure", "quantitative", ""), ("cancelado", "integer", "measure", "quantitative", ""),
    ("valido_atraso", "integer", "measure", "quantitative", ""), ("atraso_min", "real", "measure", "quantitative", ""),
    ("atraso_30", "integer", "measure", "quantitative", ""), ("atraso_60", "integer", "measure", "quantitative", ""),
]
CAPTION = {"data": "Data", "mes": "Mês", "partida_prevista": "Partida prevista", "hora_prevista": "Hora prevista",
           "dia_semana_n": "Dia da semana", "companhia": "Companhia", "orig_iata": "Origem", "dest_iata": "Destino",
           "dest_cidade": "Cidade destino", "rota": "Rota", "linha": "Linha", "atraso_min": "Atraso (min)"}
P_AERO, P_MIN, P_MES, P_JAN = "[Parameters].[Parameter 1]", "[Parameters].[Parameter 2]", "[Parameters].[Parameter 3]", "[Parameters].[Parameter 4]"
DD = f"DATEDIFF('month',[mes],{P_MES})"
CALC = [  # id, caption, datatype, role, type, formula, format
    ("c_periodo", "Período", "string", "dimension", "nominal",
     f"IF {DD} >= 0 AND {DD} < {P_JAN} THEN 'Atual' ELSEIF {DD} >= {P_JAN} AND {DD} < 2*{P_JAN} THEN 'Anterior' END", ""),
    ("c_sai", "Sai do aeroporto", "boolean", "dimension", "nominal", f"[orig_iata] = {P_AERO}", ""),
    ("c_voos", "Voos", "integer", "measure", "quantitative", "SUM([realizado]) + SUM([cancelado])", "n#,##0"),
    ("c_atr", "% atraso > 30 min", "real", "measure", "quantitative", "SUM([atraso_30]) / SUM([valido_atraso])", "p0.0%"),
    ("c_grave", "% atraso > 60 min", "real", "measure", "quantitative", "SUM([atraso_60]) / SUM([valido_atraso])", "p0.0%"),
    ("c_canc", "% cancelado", "real", "measure", "quantitative", "SUM([cancelado]) / ([c_voos])", "p0.0%"),
    ("c_med", "Atraso mediano (min)", "real", "measure", "quantitative", "MEDIAN([atraso_min])", "n#,##0"),
    ("c_amostra", "Amostra suficiente", "boolean", "measure", "nominal", f"[c_voos] >= {P_MIN}", ""),
]
for k, lab, num, den in [("atr", "% atraso > 30 min", "atraso_30", "valido_atraso"), ("grave", "% atraso > 60 min", "atraso_60", "valido_atraso")]:
    for per, sfx in (("Atual", "a"), ("Anterior", "b")):
        CALC.append((f"c_{k}_{sfx}", f"{lab} ({per.lower()})", "real", "measure", "quantitative",
                     f"SUM(IIF([c_periodo]='{per}',[{num}],0)) / SUM(IIF([c_periodo]='{per}',[{den}],0))", "p0.0%"))
for per, sfx in (("Atual", "a"), ("Anterior", "b")):
    CALC += [(f"c_voos_{sfx}", f"Voos ({per.lower()})", "integer", "measure", "quantitative",
              f"SUM(IIF([c_periodo]='{per}',[realizado]+[cancelado],0))", "n#,##0"),
             (f"c_canc_{sfx}", f"% cancelado ({per.lower()})", "real", "measure", "quantitative",
              f"SUM(IIF([c_periodo]='{per}',[cancelado],0)) / [c_voos_{sfx}]", "p0.0%"),
             (f"c_med_{sfx}", f"Atraso mediano ({per.lower()})", "real", "measure", "quantitative",
              f"MEDIAN(IIF([c_periodo]='{per}',[atraso_min],NULL))", "n#,##0")]
CALC += [
    ("c_v_atr", "Var. atraso (p.p.)", "real", "measure", "quantitative", "([c_atr_a] - [c_atr_b]) * 100", "n+0.0;-0.0;0.0"),
    ("c_v_grave", "Var. atraso grave (p.p.)", "real", "measure", "quantitative", "([c_grave_a] - [c_grave_b]) * 100", "n+0.0;-0.0;0.0"),
    ("c_v_canc", "Var. cancelamento (p.p.)", "real", "measure", "quantitative", "([c_canc_a] - [c_canc_b]) * 100", "n+0.0;-0.0;0.0"),
    ("c_v_med", "Var. atraso mediano (min)", "real", "measure", "quantitative", "[c_med_a] - [c_med_b]", "n+0;-0;0"),
    ("c_frase", "Conclusão", "string", "measure", "nominal",
     f"'Saindo de ' + {P_AERO} + ', ' + STR(ROUND([c_atr_a]*100,1)) + '% dos voos atrasaram mais de 30 min ('"
     " + STR([c_voos_a]) + ' voos), ' + IIF([c_v_atr] > 0, 'pior', 'melhor') + ' que o período anterior em '"
     " + STR(ROUND(ABS([c_v_atr]),1)) + ' p.p. Cancelamentos: ' + STR(ROUND([c_canc_a]*100,1)) + '%.'"
     " + IIF([c_voos_a] < " + P_MIN + ", ' Amostra pequena: use com cautela.', '')", ""),
]
CAPS = {c[0]: c[1] for c in CALC}

def fml(f):  # troca ids internos [c_x] pelo nome físico da coluna
    for cid in sorted(CAPS, key=len, reverse=True):
        f = f.replace(f"[{cid}]", f"[{cid}]")
    return f

def col_xml():
    out = []
    for n, dt, role, typ, ext in BASE:
        cap = f" caption={quoteattr(CAPTION[n])}" if n in CAPTION else ""
        if n == "dia_semana_n":
            al = "".join(f"<alias key='{i}' value='{d}' />" for i, d in enumerate(["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"], 1))
            out.append(f"<column{cap} datatype='{dt}' name='[{n}]' role='{role}' type='{typ}'><aliases>{al}</aliases></column>")
        else:
            out.append(f"<column{cap} datatype='{dt}' name='[{n}]' role='{role}' type='{typ}'{ext} />")
    for cid, cap, dt, role, typ, f, fmt in CALC:
        df = f" default-format={quoteattr(fmt)}" if fmt else ""
        out.append(f"<column caption={quoteattr(cap)} datatype='{dt}'{df} name='[{cid}]' role='{role}' type='{typ}'>"
                   f"<calculation class='tableau' formula={quoteattr(fml(f))} /></column>")
    return "\n".join(out)

def param_xml():
    mem = "".join(f"<member value={quoteattr(chr(34) + a + chr(34))} />" for a in AEROS)
    return f"""<datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>
<aliases enabled='yes' />
<column caption='Aeroporto de saída' datatype='string' name='[Parameter 1]' param-domain-type='list' role='measure' type='nominal' value='&quot;NAT&quot;'>
<calculation class='tableau' formula='&quot;NAT&quot;' /><members>{mem}</members></column>
<column caption='Mínimo de voos' datatype='integer' name='[Parameter 2]' param-domain-type='range' role='measure' type='quantitative' value='30'>
<calculation class='tableau' formula='30' /><range granularity='10' max='500' min='10' /></column>
<column caption='Mês final' datatype='date' name='[Parameter 3]' param-domain-type='any' role='measure' type='quantitative' value='#2026-09-01#'>
<calculation class='tableau' formula='#2026-09-01#' /></column>
<column caption='Janela (meses)' datatype='integer' name='[Parameter 4]' param-domain-type='range' role='measure' type='quantitative' value='3'>
<calculation class='tableau' formula='3' /><range granularity='1' max='4' min='1' /></column>
</datasource>"""

def ds_xml():
    return f"""<datasource caption='Voos ANAC' inline='true' name='{DS}' version='18.1'>
<connection class='federated'>
<named-connections>
<named-connection caption='voos' name='hyper.0voosanac'>
<connection authentication='auth-none' author-locale='pt_BR' class='hyper' dbname='Data/voos.hyper' default-settings='yes' schema='Extract' sslmode='' tablename='Extract' username='tableau_internal_user' />
</named-connection>
</named-connections>
<relation connection='hyper.0voosanac' name='Extract' table='[Extract].[Extract]' type='table' />
</connection>
<aliases enabled='yes' />
{col_xml()}
<layout dim-ordering='alphabetic' dim-percentage='0.5' measure-ordering='alphabetic' measure-percentage='0.4' show-structure='true' />
</datasource>"""

# ---------------- instâncias ----------------
TYPE = {n: (role, typ) for n, dt, role, typ, ext in BASE}
TYPE.update({c[0]: (c[3], c[4]) for c in CALC})
CALC_IDS = {c[0] for c in CALC}
AGG_CALC = {c[0] for c in CALC if c[3] == "measure"}
DER = {"none": "None", "sum": "Sum", "avg": "Avg", "usr": "User", "attr": "Attribute", "collect": "Collect", "cnt": "Count"}

def inst(der, n, t):
    return f"[{DS}].[{der}:{n}:{t}]"

def deps(instances, params=False):
    seen, ci = set(), []
    for der, n, t in instances:
        k = (der, n, t)
        if k in seen: continue
        seen.add(k)
        ty = {"nk": "nominal", "ok": "ordinal", "qk": "quantitative"}[t]
        ci.append(f"<column-instance column='[{n}]' derivation='{DER[der]}' name='[{der}:{n}:{t}]' pivot='key' type='{ty}' />")
    p = ""
    if params:
        p = "<datasource-dependencies datasource='Parameters'>" + "".join(
            f"<column caption={quoteattr(c)} datatype='{d}' name='[Parameter {i}]' role='measure' type='{t}' value={quoteattr(v)}><calculation class='tableau' formula={quoteattr(v)} /></column>"
            for i, c, d, t, v in [(1, "Aeroporto de saída", "string", "nominal", '"NAT"'), (2, "Mínimo de voos", "integer", "quantitative", "30"),
                                  (3, "Mês final", "date", "quantitative", "#2026-09-01#"), (4, "Janela (meses)", "integer", "quantitative", "3")]) + "</datasource-dependencies>"
    return (f"<datasource-dependencies datasource='{DS}'>\n{col_xml()}\n" + "\n".join(ci) + "\n</datasource-dependencies>" + p)

def f_member(der, n, t, val):
    return (f"<filter class='categorical' column='{inst(der, n, t)}'><groupfilter function='member' level='[{der}:{n}:{t}]' "
            f"member={quoteattr(val)} user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' /></filter>")

F_SAI = (("none", "c_sai", "nk"), f_member("none", "c_sai", "nk", "true"))
F_ATUAL = (("none", "c_periodo", "nk"), f_member("none", "c_periodo", "nk", '"Atual"'))
F_AMOS = (("usr", "c_amostra", "nk"), f_member("usr", "c_amostra", "nk", "true"))

def worksheet(name, title, rows, cols, mark, enc, filters, extra_inst=(), sorts="", label=None, show_labels=False, map_=False):
    insts = [f[0] for f in filters] + list(extra_inst) + [(e[1], e[2], e[3]) for e in enc]
    for ax in (rows, cols):
        for a in ax:
            if not isinstance(a, str): insts.append(a)
    def axis(a):
        return " / ".join(x if isinstance(x, str) else inst(*x) for x in a) if a else ""
    encx = "".join(f"<{e[0]} column='{inst(e[1], e[2], e[3])}' />" for e in enc)
    lab = ""
    if label:
        lab = "<customized-label><formatted-text>" + "".join(
            f"<run{' bold=' + quoteattr('true') if b else ''}{' fontsize=' + quoteattr(str(sz)) if sz else ''}>{escape(t)}</run>" for t, b, sz in label) + "</formatted-text></customized-label>"
    style = ""
    if show_labels or label:
        style = "<style><style-rule element='mark'><format attr='mark-labels-show' value='true' /><format attr='mark-labels-cull' value='true' /></style-rule></style>"
    tit = f"<layout-options><title><formatted-text><run bold='true' fontsize='12'>{escape(title)}</run></formatted-text></title></layout-options>"
    mapsrc = "<mapsources><mapsource name='Tableau' /></mapsources>" if map_ else ""
    return f"""<worksheet name={quoteattr(name)}>
{tit}
<table>
<view>
<datasources><datasource caption='Voos ANAC' name='{DS}' /><datasource name='Parameters' /></datasources>
{mapsrc}
{deps(insts, params=True)}
{''.join(f[1] for f in filters)}
{sorts}
<aggregation value='true' />
</view>
<style />
<panes><pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>
<mark class='{mark}' />
<encodings>{encx}</encodings>
{lab}
{style}
</pane></panes>
<rows>{axis(rows)}</rows>
<cols>{axis(cols)}</cols>
</table>
</worksheet>"""

import uuid
def uuid_for(s): return str(uuid.uuid5(uuid.NAMESPACE_DNS, "voa-" + s)).upper()

U = lambda n: ("usr", n, "qk")
sheets = []
# KPIs
kpi_label = [("Atraso > 30 min  ", True, 10), ("<" + inst(*U("c_atr_a")) + ">", True, 18), ("   var. ", False, 9), ("<" + inst(*U("c_v_atr")) + ">", False, 9), (" p.p.\n", False, 9),
             ("Atraso > 60 min  ", True, 10), ("<" + inst(*U("c_grave_a")) + ">", True, 18), ("   var. ", False, 9), ("<" + inst(*U("c_v_grave")) + ">", False, 9), (" p.p.\n", False, 9),
             ("Cancelamento  ", True, 10), ("<" + inst(*U("c_canc_a")) + ">", True, 18), ("   var. ", False, 9), ("<" + inst(*U("c_v_canc")) + ">", False, 9), (" p.p.\n", False, 9),
             ("Atraso mediano  ", True, 10), ("<" + inst(*U("c_med_a")) + ">", True, 18), (" min   var. ", False, 9), ("<" + inst(*U("c_v_med")) + ">", False, 9), (" min\n", False, 9),
             ("Voos no período: ", False, 9), ("<" + inst(*U("c_voos_a")) + ">", False, 9), ("  | anterior: ", False, 9), ("<" + inst(*U("c_voos_b")) + ">", False, 9)]
kenc = [("text", *U(x)) for x in ["c_atr_a", "c_v_atr", "c_grave_a", "c_v_grave", "c_canc_a", "c_v_canc", "c_med_a", "c_v_med", "c_voos_a", "c_voos_b"]]
sheets.append(worksheet("KPIs", "Quanto atrasa e cancela, contra o período anterior?", [], [], "Text", kenc, [F_SAI], label=kpi_label))
# Conclusão
sheets.append(worksheet("Conclusão", "O que os dados dizem", [], [], "Text", [("text", "usr", "c_frase", "nk")], [F_SAI],
                        label=[("<" + inst("usr", "c_frase", "nk") + ">", False, 11)]))
# Mapa de rotas
menc = [("lod", "none", "dest_iata", "nk"), ("color", *U("c_atr")), ("size", *U("c_voos")), ("text", "none", "dest_iata", "nk"),
        ("tooltip", *U("c_canc")), ("tooltip", *U("c_med")), ("lod", "none", "dest_cidade", "nk")]
sheets.append(worksheet("Mapa de rotas", "Para onde voa e quais rotas atrasam mais?", [("avg", "dest_lat", "qk")],
                        [("avg", "dest_lon", "qk")], "Circle", menc, [F_SAI, F_ATUAL], map_=True))
# Mapa de calor
henc = [("color", *U("c_atr")), ("tooltip", *U("c_voos")), ("tooltip", *U("c_canc"))]
sheets.append(worksheet("Mapa de calor", "Qual horário de saída atrasa menos?", [("none", "dia_semana_n", "ok")], [("none", "hora_prevista", "ok")],
                        "Square", henc, [F_SAI, F_ATUAL]))
# Rankings
def ranking(nome, titulo, dim):
    srt = f"<sort class='computed' column='{inst('none', dim, 'nk')}' direction='DESC' using='{inst(*U('c_atr'))}' />"
    enc = [("text", *U("c_atr")), ("tooltip", *U("c_voos")), ("tooltip", *U("c_grave")), ("tooltip", *U("c_canc")), ("tooltip", *U("c_med"))]
    return worksheet(nome, titulo, [("none", dim, "nk")], [U("c_atr")], "Bar", enc, [F_SAI, F_ATUAL, F_AMOS], sorts=srt, show_labels=True)
sheets.append(ranking("Ranking companhias", "Qual companhia atrasa mais? (mínimo de voos aplicado)", "companhia"))
sheets.append(ranking("Ranking rotas", "Qual rota atrasa mais? (mínimo de voos aplicado)", "rota"))

# ---------------- dashboard ----------------
def deps_params():
    d = deps([], params=True)
    return d[d.index("<datasource-dependencies datasource='Parameters'>"):]
W, H = 1400, 900
def z(id_, name, x, y, w, h, extra=""):
    return f"<zone h='{h}' id='{id_}' name={quoteattr(name)} w='{w}' x='{x}' y='{y}'{extra} />"
def pz(id_, param, x, y, w, h):
    return f"<zone h='{h}' id='{id_}' mode='compact' param='{param}' type-v2='paramctrl' w='{w}' x='{x}' y='{y}' />"
title = ("<zone h='5000' id='20' type-v2='text' w='60000' x='0' y='0'><formatted-text>"
         "<run bold='true' fontcolor='#1f3a5f' fontsize='18'>Voa no horário?</run>"
         "<run fontcolor='#666666' fontsize='10'>  ANAC VRA | voos regulares de passageiros | horário de Brasília</run></formatted-text></zone>")
zones = (title +
         pz(21, P_AERO, 60000, 0, 10000, 5000) + pz(22, P_MES, 70000, 0, 10000, 5000) + pz(23, P_JAN, 80000, 0, 10000, 5000) + pz(24, P_MIN, 90000, 0, 10000, 5000) +
         z(3, "KPIs", 0, 5000, 30000, 33000) + z(4, "Conclusão", 0, 38000, 30000, 12000) +
         z(5, "Mapa de rotas", 30000, 5000, 40000, 45000) + z(6, "Mapa de calor", 70000, 5000, 30000, 45000) +
         z(7, "Ranking companhias", 0, 50000, 40000, 50000) + z(8, "Ranking rotas", 40000, 50000, 60000, 50000))
dash = f"""<dashboard name='Painel'>
<style />
<size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' />
<datasources><datasource name='Parameters' /></datasources>
{deps_params()}
<zones><zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>{zones}</zone></zones>
</dashboard>"""
srcs = ["Ranking companhias", "Ranking rotas", "Mapa de rotas", "Mapa de calor"]
actions = "<actions>" + "".join(
    f"""<action caption={quoteattr('Filtrar por ' + s)} name='[Action{i}_{uuid_for(s)[:8]}]'>
<activation auto-clear='true' type='on-select' />
<source dashboard='Painel' type='sheet' worksheet={quoteattr(s)} />
<command command='tsc:tsl-filter'><param name='special-fields' value='all' /><param name='target' value='Painel' /></command>
</action>""" for i, s in enumerate(srcs, 1)) + "</actions>"
names = ["KPIs", "Conclusão", "Mapa de rotas", "Mapa de calor", "Ranking companhias", "Ranking rotas"]
windows = ("<windows source-height='30'>"
           f"<window class='dashboard' maximized='true' name='Painel'><viewpoints>" +
           "".join(f"<viewpoint name={quoteattr(n)} />" for n in names) +
           "</viewpoints><active id='-1' /></window>" +
           "".join(f"<window class='worksheet' hidden='true' name={quoteattr(n)}><cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge><edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip><strip size='31'><card type='title' /></strip></edge></cards></window>" for n in names) +
           "</windows>")
twb = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook original-version='18.1' source-build='2023.1.0 (20231.23.0310.1045)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
<preferences><preference name='ui.encoding.shelf.height' value='24' /><preference name='ui.shelf.height' value='26' /></preferences>
<datasources>
{param_xml()}
{ds_xml()}
</datasources>
{actions}
<worksheets>
{''.join(sheets)}
</worksheets>
<dashboards>
{dash}
</dashboards>
{windows}
</workbook>
"""
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("Voanohorario.twb", twb)
    zf.write(HYPER, "Data/voos.hyper")
open(OUT.replace(".twbx", ".twb"), "w", encoding="utf-8").write(twb)
print("ok", OUT)
