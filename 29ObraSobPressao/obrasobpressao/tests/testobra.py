"""Compara a planilha com o Python nas escolhas gravadas e em outras, recalculando no LibreOffice quando ele existe."""
import shutil
import subprocess
from pathlib import Path

import pytest
from openpyxl import load_workbook

import conferir
from base import ETAPAS, PADRAO, custos

RAIZ = Path(__file__).parent.parent
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
D = custos()


def compara(arq, esc):
    p, r = load_workbook(arq, data_only=True)["Painel"], conferir.obra(D, **esc)
    for ref, k in (("B19", "orcado"), ("E5", "material"), ("E6", "mao"), ("E7", "atraso"), ("E9", "final"), ("F8", "estouro")):
        assert abs(p[ref].value - r[k]) < 1e-6 * max(1, abs(r[k])) + 1e-7, (ref, p[ref].value, r[k])
    assert p["B21"].value == "ok"


def test_planilha_gravada_igual_ao_python():
    compara(RAIZ / "ObraSobPressao.xlsx", PADRAO)


@pytest.mark.skipif(not shutil.which("soffice"), reason="precisa do LibreOffice para recalcular")
@pytest.mark.parametrize("muda", [dict(uf="SP", inicio=201701, prazo=12, atraso=0), dict(uf="AC", inicio=202106, prazo=24, atraso=12, area=350), dict(uf="RS", inicio=202501, prazo=20, atraso=3, projecao=0.08), dict(uf="DF", inicio=202611, prazo=24, atraso=12, canteiro=0.15), dict(uf="TO", inicio=201910, prazo=13, atraso=1, reserva=0.1)])
def test_outras_escolhas(tmp_path, muda):
    esc = {**PADRAO, **muda}
    w = load_workbook(RAIZ / "ObraSobPressao.xlsx")
    p = w["Painel"]
    for ref, k in (("B5", "uf"), ("B7", "area"), ("B8", "prazo"), ("B9", "atraso"), ("B10", "reserva"), ("B11", "canteiro"), ("B12", "projecao")):
        p[ref] = esc[k]
    p["B6"] = f"{MESES[esc['inicio'] % 100 - 1]} {esc['inicio'] // 100}"
    w.save(tmp_path / "x.xlsx")
    subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file://{tmp_path}/perfil", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", str(tmp_path / "s"), str(tmp_path / "x.xlsx")], check=True, capture_output=True, timeout=180)
    compara(tmp_path / "s" / "x.xlsx", esc)


def test_sem_erro_e_com_formulas():
    v, f = load_workbook(RAIZ / "ObraSobPressao.xlsx", data_only=True), load_workbook(RAIZ / "ObraSobPressao.xlsx")
    assert not [c.coordinate for ws in v for l in ws.iter_rows() for c in l if isinstance(c.value, str) and c.value.startswith("#")]
    assert sum(isinstance(c.value, str) and c.value.startswith("=") for ws in f for l in ws.iter_rows() for c in l) > 3000


def test_etapas_somam_um():
    assert abs(sum(e[1] for e in ETAPAS) - 1) < 1e-9 and abs(sum(e[2] for e in ETAPAS) - 1) < 1e-9


def test_preco_parado_nao_estoura():
    fixo = {"RN": {m: (100.0, 100.0) for m in D["RN"]}}
    assert abs(conferir.obra(fixo, "RN", 202001, 1000, 18, 0, 0.1, 0)["estouro"]) < 1e-12


def test_material_e_mao_somam_o_total_do_ibge():
    import json
    r = {x["id"]: {s["localidade"]["id"]: s["serie"] for s in x["resultados"][0]["series"]} for x in json.loads((RAIZ / "dados" / "sinapi.json").read_text(encoding="utf-8"))}
    assert all(abs(float(r["9327"][u][m]) - float(r["9328"][u][m]) - float(r["9329"][u][m])) < 0.02 for u in r["9327"] for m in r["9327"][u])
