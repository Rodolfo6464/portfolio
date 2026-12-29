import numpy as np
import polars as pl
import pytest
from scipy.sparse import identity
from scipy.sparse.linalg import spsolve

import rede


@pytest.fixture(scope="module")
def r():
    return rede.Rede()


def test_carteira_fecha_com_o_patrimonio():
    f = rede.fechamento()
    assert f["ate 1% (%)"] > 95 and abs(f["soma dos itens / patrimonio"] - 1) < 0.02


def test_ninguem_repetido(r):
    assert r.nos["fundo"].is_unique().all()
    assert r.lig.select("origem", "destino").is_duplicated().sum() == 0


def test_exemplo_feito_a_mao():
    """A tem 50% em B; B tem 80% em C. Se C perde tudo, B perde 80% e A perde 40%."""
    x = object.__new__(rede.Rede)
    x.n = 3
    x.W = rede.csr_matrix(([0.5, 0.8], ([0, 1], [1, 2])), shape=(3, 3))
    assert np.allclose(x.queda({2: 1.0}), [0.4, 0.8, 1.0])
    assert np.allclose(x.queda({1: 0.5}), [0.25, 0.5, 0.0])


def test_cadeia_igual_ao_sistema_linear(r):
    """Sem bater no teto de 100%, a soma camada por camada é a solução de (I - W) x = choque."""
    no = int(r.nos.filter(pl.col("nome").str.contains("CAPSTONE MACRO MASTER"))["no"][0])
    x = r.queda({no: 0.1})
    b = np.zeros(r.n)
    b[no] = 0.1
    y = spsolve((identity(r.n) - r.W).tocsc(), b)
    assert np.abs(x - y).max() < 1e-9


def test_choque_maior_nunca_atinge_menos(r):
    no = int(np.argmax(np.bincount(r.d, r.v, r.n)))
    assert (r.queda({no: 0.5}) <= r.queda({no: 1.0}) + 1e-12).all()


def test_previsao_da_queda_de_outubro(r):
    t = rede.resumo_previsao(r.previsto("antes", "depois"))
    assert t["fundos"] > 3000 and t["correlacao"] > 0.98 and t["erro mediano (pontos)"] < 0.05


def test_dupla_contagem(r):
    d = r.dupla_contagem()
    assert abs(d["patrimonio somado"] - d["investido em fundos da base"] - d["patrimonio sem repetir"]) < 1
    assert d["investido em fundos da base"] <= d["investido em outros fundos"]
