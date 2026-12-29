from collections import defaultdict
from pathlib import Path

import pytest
from openpyxl import load_workbook

import conferir
import gerarbase

RAIZ = Path(__file__).parent.parent


@pytest.fixture(scope="module")
def w():
    return load_workbook(RAIZ / "CincoEmpresas.xlsx", data_only=True)


def rotulos(ws, col, val):
    return {ws.cell(n, col).value: ws.cell(n, val).value for n in range(4, 60) if ws.cell(n, col).value}


def test_partidas_dobradas():
    s = defaultdict(float)
    for r in conferir.ler("lancamentos"):
        s[r["empresa"], r["mes"], r["historico"]] += float(r["valor"])
    assert max(abs(v) for v in s.values()) < 0.01


def test_base_reproduz():
    L, _, _ = gerarbase.gerar()
    gravado = conferir.ler("lancamentos")
    assert [(e, str(m), c, g, f"{v:.2f}", h) for e, m, c, g, v, h in L] == [tuple(r.values()) for r in gravado]


def test_planilha_igual_ao_python(w):
    mes = w["Painel"]["B5"].value
    c, d, b = conferir.consolidar(mes), rotulos(w["Demonstracoes"], 1, 2), rotulos(w["Demonstracoes"], 5, 6)
    pares = [(d["Receita de clientes"], c["receita"]), (d["Lucro do grupo"], c["lucro do grupo"]), (d["Parte dos minoritários"], c["lucro dos minoritários"]),
             (b["Total do ativo"], c["ativo"]), (b["Total do passivo"], c["passivo"]), (b["Total do patrimônio"], c["patrimônio"]), (b["Minoritários"], c["patrimônio dos minoritários"])]
    for planilha, python in pares:
        assert abs(planilha - python) < 1


def test_encontra_os_dois_erros_plantados(w):
    p = rotulos(w["Painel"], 1, 2)
    assert p["Diferenças entre empresas encontradas"] == 4 and p["Ainda sem explicação"] == 0
    dif = [w["Conciliacao"].cell(n, 4).value for n in range(5, 17)]
    assert sorted(x for x in dif if x) == [6600, 6600, 380000, 380000]


def test_conferencias_e_formulas(w):
    assert rotulos(w["Painel"], 1, 2)["Conferências"] == "ok"
    n = 0
    for ws in load_workbook(RAIZ / "CincoEmpresas.xlsx"):
        for linha in ws.iter_rows():
            for c in linha:
                if isinstance(c.value, str) and c.value.startswith("="):
                    n += 1
                    v = w[ws.title][c.coordinate].value
                    assert not (isinstance(v, str) and v.startswith("#")), (ws.title, c.coordinate)
    assert n > 1100


def test_sem_erro_plantado_a_conciliacao_fecha_nos_outros_meses():
    for m in range(1, 12):
        assert abs(conferir.consolidar(m)["sobra entre empresas"]) < 0.05
