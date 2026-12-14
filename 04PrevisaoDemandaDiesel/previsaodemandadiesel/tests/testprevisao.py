"""Testes das funções de previsao.py. Rodar: python -m pytest -q"""
import os, sys
import numpy as np
import pandas as pd
import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import previsao as pv

ARQ = os.path.join(RAIZ, "dados", "vendascombustiveism319902025.csv")
ARQ_SEG = os.path.join(RAIZ, "dados", "vendascombustiveissegmentom3.csv")


@pytest.fixture(scope="module")
def sintetica():
    """Série mensal com tendência e sazonalidade conhecidas (8 anos)."""
    idx = pd.date_range("2015-01-01", periods=96, freq="MS")
    t = np.arange(96)
    return pd.Series(1000 + 2 * t + 100 * np.sin(2 * np.pi * t / 12), index=idx)


@pytest.fixture(scope="module")
def vendas():
    return pv.ler(ARQ)


# ---------- carga ----------
def test_ler_converte_virgula_e_mes(tmp_path):
    f = tmp_path / "x.csv"
    f.write_text("ANO;MÊS;GRANDE REGIÃO;UNIDADE DA FEDERAÇÃO;PRODUTO;VENDAS\n2020;FEV;R;UF;ÓLEO DIESEL;1234,5\n", encoding="utf-8-sig")
    d = pv.ler(f)
    assert d.VENDAS.iloc[0] == 1234.5
    assert d.data.iloc[0] == pd.Timestamp("2020-02-01")


def test_arquivo_oficial_sem_duplicadas_e_sem_vazios(vendas):
    assert not vendas.duplicated(["data", "UNIDADE DA FEDERAÇÃO", "PRODUTO"]).any()
    assert vendas.VENDAS.notna().all()
    assert vendas.data.notna().all()


def test_serie_rn_continua_e_positiva(vendas):
    s = pv.serie(vendas, uf="RIO GRANDE DO NORTE")
    assert s.isna().sum() == 0
    assert (s > 0).all()
    assert s.index.freqstr == "MS"


def test_brasil_e_soma_das_ufs(vendas):
    br = pv.serie(vendas)
    soma = sum(pv.serie(vendas, uf=u) for u in vendas["UNIDADE DA FEDERAÇÃO"].unique())
    assert np.allclose(br, soma)


def test_conferencia_segmentos_igual_ao_total(vendas):
    seg = pv.ler(ARQ_SEG)
    rn = pv.serie(vendas, uf="RIO GRANDE DO NORTE")
    s = seg[(seg["UNIDADE DA FEDERAÇÃO"] == "RIO GRANDE DO NORTE") & (seg.PRODUTO == "ÓLEO DIESEL")].groupby("data").VENDAS.sum()
    c = pd.concat([rn, s], axis=1, keys=["t", "s"]).dropna()
    assert len(c) > 100
    assert np.allclose(c.t, c.s, atol=0.01)


# ---------- métodos ----------
def test_igual_ano_passado(sintetica):
    p = pv.igual_ano_passado(sintetica, 3)
    assert list(p.index) == list(pd.date_range("2023-01-01", periods=3, freq="MS"))
    assert list(p.values) == list(sintetica.iloc[-12:-9].values)


def test_media_3_meses(sintetica):
    p = pv.media_3_meses(sintetica, 3)
    assert np.allclose(p.values, sintetica.iloc[-3:].mean())
    assert p.index[0] == sintetica.index[-1] + pd.offsets.MonthBegin()


@pytest.mark.parametrize("nome", ["ETS", "SARIMA"])
def test_modelos_devolvem_h_valores_finitos_e_proximos(sintetica, nome):
    p = pv.METODOS[nome](sintetica, 3)
    assert len(p) == 3 and np.isfinite(p).all()
    real = 1000 + 2 * np.arange(96, 99) + 100 * np.sin(2 * np.pi * np.arange(96, 99) / 12)
    assert np.abs(p.values - real).max() / real.mean() < 0.05     # série sem ruído: erro < 5%


def test_intervalos_ordenados(sintetica):
    ruido = sintetica + np.random.default_rng(1).normal(0, 20, len(sintetica))
    f = pv.ets(ruido, 3, intervalo=True)
    assert (f.inf_95 <= f.inf_80).all() and (f.inf_80 <= f.previsao).all()
    assert (f.previsao <= f.sup_80).all() and (f.sup_80 <= f.sup_95).all()
    assert ((f.sup_95 - f.inf_95) > (f.sup_80 - f.inf_80)).all()       # 95% sempre mais largo que 80%


def test_intervalos_reprodutiveis(sintetica):
    ruido = sintetica + np.random.default_rng(2).normal(0, 20, len(sintetica))
    pd.testing.assert_frame_equal(pv.ets(ruido, 3, intervalo=True), pv.ets(ruido, 3, intervalo=True))


# ---------- teste no passado ----------
def test_sem_vazamento_de_dados(sintetica):
    vistos = []
    def espiao(hist, h=3):
        vistos.append(hist.index.max())
        return pv.igual_ano_passado(hist, h)
    bt = pv.teste_no_passado(sintetica, "2021-01-01", {"espiao": espiao}, com_intervalo=False)
    assert len(vistos) == bt.origem.nunique()
    assert all(v == o for v, o in zip(vistos, sorted(bt.origem.unique())))
    assert (bt.mes > bt.origem).all()                     # só prevê depois do que viu
    assert set(bt.h) == {1, 2, 3}


def test_teste_no_passado_estrutura(sintetica):
    bt = pv.teste_no_passado(sintetica, "2022-01-01")
    assert set(bt.metodo) == set(pv.METODOS) | {"ETS intervalo"}
    assert np.allclose(bt.erro, bt.previsto - bt.real)
    assert bt[bt.metodo == "ETS intervalo"][["inf_80", "sup_80", "inf_95", "sup_95"]].notna().all().all()


# ---------- métricas ----------
def test_metricas_valores_conhecidos():
    g = pd.DataFrame({"real": [100.0, 200.0], "previsto": [110.0, 190.0]})
    m = pv.metricas(g)
    assert m["MAE (m³)"] == 10
    assert m["WAPE (%)"] == pytest.approx(100 * 20 / 300)
    assert m["viés (%)"] == pytest.approx(0)
    assert m["RMSE (m³)"] == pytest.approx(10)


def test_cobertura():
    iv = pd.DataFrame({"real": [5, 15, 25, 35], "inf_80": [0, 0, 0, 0], "sup_80": [10, 20, 20, 20],
                       "inf_95": [0, 0, 0, 0], "sup_95": [40, 40, 40, 30]})
    c = pv.cobertura(iv)
    assert c[80] == 50 and c[95] == 75


def test_estoque_seguranca():
    assert pv.estoque_seguranca(100, 0.5) == pytest.approx(0)
    assert pv.estoque_seguranca(100, 0.95, 0.15) == pytest.approx(1.6448536 * 100 * 0.15, rel=1e-5)
    assert pv.estoque_seguranca(100, 0.99) > pv.estoque_seguranca(100, 0.95)


# ---------- notebook inteiro ----------
@pytest.mark.slow
def test_notebook_roda_do_zero(tmp_path):
    import shutil, nbformat
    from nbclient import NotebookClient
    for item in ["dados", "previsao.py", "previsaodieselrn.ipynb"]:
        src = os.path.join(RAIZ, item)
        (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, tmp_path / item)
    nb = nbformat.read(tmp_path / "previsaodieselrn.ipynb", 4)
    for c in nb.cells:
        if c.cell_type == "code":
            c.outputs = []
    NotebookClient(nb, timeout=1800, kernel_name="python3", resources={"metadata": {"path": str(tmp_path)}}).execute()
    erros = [o for c in nb.cells if c.cell_type == "code" for o in c.outputs if o.output_type == "error"]
    assert not erros
    assert len(os.listdir(tmp_path / "img")) == 15
