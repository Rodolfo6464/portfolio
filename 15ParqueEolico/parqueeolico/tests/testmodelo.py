from pathlib import Path

import pytest
from openpyxl import load_workbook

import conferir as c

RAIZ = Path(__file__).parent.parent
PRECOS, PRAZOS = [240, 270, 300, 350, 400], [3, 5, 10, 15, 20]


@pytest.fixture(scope="module")
def valores():
    return load_workbook(RAIZ / "ParqueEolicoRN.xlsx", data_only=True)


def igual(celula, conta):
    if conta is None:
        assert celula == "não recupera"
    else:
        assert abs(celula - conta) < 1e-6


def test_sem_erro_e_com_formulas(valores):
    formulas = 0
    for ws in load_workbook(RAIZ / "ParqueEolicoRN.xlsx"):
        for linha in ws.iter_rows():
            for cel in linha:
                if isinstance(cel.value, str) and cel.value.startswith("="):
                    formulas += 1
                    v = valores[ws.title][cel.coordinate].value
                    assert not (isinstance(v, str) and v.startswith("#")), (ws.title, cel.coordinate)
    assert formulas > 2000


def test_cenarios(valores):
    for i, corte in enumerate(c.cenarios()):
        assert abs(valores["Resumo"].cell(16 + i, 2).value - corte) < 1e-9
        igual(valores["Resumo"].cell(16 + i, 3).value, c.retorno(c.fluxo(corte)))


def test_as_50_combinacoes(valores):
    r = valores["Resumo"]
    for i, corte in enumerate(c.cenarios()):
        for j in range(5):
            igual(r.cell(26 + i, 2 + j).value, c.retorno(c.fluxo(corte, preco=PRECOS[j])))
            igual(r.cell(35 + i, 2 + j).value, c.retorno(c.fluxo(corte, anos=PRAZOS[j])))


def test_corte_maximo_e_preco_minimo(valores):
    r = valores["Resumo"]
    assert abs(r["G7"].value - c.corte_maximo()) < 1e-6
    for i, corte in enumerate(c.cenarios()):
        assert abs(c.retorno(c.fluxo(corte, preco=r.cell(16 + i, 4).value)) - 0.12) < 1e-6


def test_fluxo_ano_a_ano(valores):
    f = valores["Fluxo"]
    linha = next(n for n in range(5, 40) if f.cell(n, 1).value == "Fluxo do acionista")
    conta = c.fluxo(c.cenarios()[2])
    assert max(abs(f.cell(linha, 3 + k).value - conta[k]) for k in range(22)) < 1e-9


def test_conferencias_internas(valores):
    assert valores["Conferencia"]["D14"].value == "ok"
