import os, sys
import pandas as pd
import pytest

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
import dados as D


@pytest.fixture(scope="module")
def base():
    return D.montar()


def test_divisao_por_data(base):
    tr, va, te = (base[base.periodo == k] for k in ("treino", "validacao", "teste"))
    assert tr.data.max() < D.CORTE_VALIDACAO <= va.data.min()
    assert va.data.max() < D.CORTE_TESTE <= te.data.min()
    assert set(base.baixa) == {0, 1} and ((base.nota <= 2) == (base.baixa == 1)).all()


def test_rotulos_manuais_casam_um_a_um_e_estao_no_teste(base):
    g = pd.read_csv("dados/rotulosmanuais.csv")
    m = g.merge(base, on=["avaliacao", "pedido", "trecho"], how="left", validate="one_to_one", suffixes=("", "_b"))
    assert len(m) == 300 and m.texto.notna().all()
    assert (m.periodo == "teste").all() and (m.nota <= 2).all() and (m.nota == m.nota_b).all()


def test_atraso_so_para_pedidos_entregues(base):
    assert base.loc[base.atrasou.notna(), "atrasou"].isin([0, 1]).all()
