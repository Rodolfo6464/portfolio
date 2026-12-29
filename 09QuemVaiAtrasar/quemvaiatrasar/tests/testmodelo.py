import json, os, sys
import numpy as np
import pandas as pd
import pytest

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AQUI)
os.chdir(AQUI)
import modelo as m


def pedidos_falsos():
    """Seis pedidos com datas escolhidas para conferir o que entra no histórico."""
    return pd.DataFrame({
        "seller_id": ["a", "a", "a", "b", "b", "a"],
        "compra": pd.to_datetime(["2018-01-01", "2018-01-02", "2018-01-20", "2018-01-03", "2018-01-25", "2018-03-01"]),
        "entrega": pd.to_datetime(["2018-01-10", "2018-01-30", "2018-02-05", "2018-01-08", "2018-02-01", "2018-03-09"]),
        m.ALVO: [1, 0, 1, 1, 0, 0],
        "valor": [5.0, 3.0, 2.0, 7.0, 1.0, 4.0],
    })


def test_janela_so_usa_entregas_anteriores_a_compra():
    d = pedidos_falsos()
    s, q = m.janela(d, m.ALVO, "seller_id")
    # vendedor a: na compra de 20/01 só a entrega de 10/01 tinha acontecido; em 01/03, três entregas (1 + 0 + 1)
    # vendedor b: na compra de 25/01 a entrega de 08/01 (atrasada) já tinha acontecido
    assert list(q) == [0, 0, 1, 0, 1, 3]
    assert list(s) == [0, 0, 1, 0, 1, 2]


def test_janela_com_dias():
    d = pedidos_falsos()
    s, q = m.janela(d, "valor", dias=10)
    # compra de 25/01: entregas de 10/01 (fora, 15 dias antes) e 08/01 (fora); nenhuma nos 10 dias
    assert q[4] == 0
    # compra de 20/01: a janela começa em 10/01, então entra a entrega de 10/01 e fica fora a de 08/01
    assert q[2] == 1 and s[2] == 5.0


def test_suavizar_puxa_para_a_referencia():
    assert m.suavizar(np.array([0.0]), np.array([0.0]), 0.1)[0] == pytest.approx(0.1)
    assert m.suavizar(np.array([50.0]), np.array([100.0]), 0.1, peso=0)[0] == pytest.approx(0.5)


def test_recorte_treino_so_tem_alvo_conhecido():
    d = pedidos_falsos()
    tr, te = m.recorte(d, "2018-02-01")
    assert (tr.entrega < "2018-02-01").all()
    assert len(tr) == 3  # o pedido de 02/01, entregue em 30/01, entra; o de 20/01, entregue em 05/02, não
    assert len(te) == 0
    tr, te = m.recorte(d, "2018-01-01")
    assert len(tr) == 0 and len(te) == 5


def test_topk_e_custo_maximo():
    y = np.array([1, 0, 0, 0, 1, 0, 0, 0, 0, 0])
    p = np.array([.9, .8, .1, .1, .7, .1, .1, .1, .1, .1])
    r = m.topk(y, p, 0.3)
    assert r["precisao"] == pytest.approx(2 / 3)
    assert r["cobertura"] == pytest.approx(1.0)
    assert r["lift"] == pytest.approx((2 / 3) / 0.2)
    assert m.custo_maximo(0.10, {"custo do atraso": 50, "eficacia": 0.3}) == pytest.approx(1.5)


@pytest.fixture(scope="module")
def base():
    d = m.montar_base()
    return d[(d.compra >= "2017-06-01") & (d.compra < "2018-01-01")].reset_index(drop=True)


def test_base_um_registro_por_pedido(base):
    assert base.pedido.is_unique
    assert set(base[m.ALVO].unique()) <= {0, 1}
    assert (base.entrega > base.compra).all()


def test_historico_do_vendedor_bate_com_contagem_direta(base):
    """Confere a variável calculada contra uma contagem feita pedido a pedido, numa amostra."""
    d = m.montar_base()
    amostra = d.sample(200, random_state=1)
    for _, r in amostra.iterrows():
        anteriores = d[(d.seller_id == r.seller_id) & (d.entrega < r.compra)]
        assert r.vendedor_entregas == len(anteriores)


def test_shap_logistico_soma_o_logit(base):
    mod = m.ModeloLogistico().fit(base, base[m.ALVO].values)
    X = base.sample(50, random_state=0)
    c = mod.shap(X)
    z = mod.pipe.decision_function(m.preparar(X))
    assert np.allclose(c.sum(axis=1).values, z, atol=1e-6)


def test_shap_lightgbm_igual_a_biblioteca_shap(base):
    shap = pytest.importorskip("shap")
    mod = m.ModeloLGBM(n_estimators=60).fit(base, base[m.ALVO].values)
    X = base.sample(50, random_state=0)
    nosso = mod.shap(X).drop(columns="base").values
    ref = shap.TreeExplainer(mod.modelo).shap_values(mod._cat(X))
    ref = ref[1] if isinstance(ref, list) else ref
    assert np.allclose(nosso, ref, atol=1e-6)


def test_combinado_soma_o_logit_da_previsao(base):
    mod = m.ModeloCombinado(n_estimators=60).fit(base, base[m.ALVO].values)
    X = base.sample(50, random_state=0)
    p = mod.predict_proba(X)[:, 1]
    assert np.allclose(mod.shap(X).sum(axis=1).values, m.logit(p), atol=1e-6)


def test_treino_reprodutivel(base):
    X = base.sample(300, random_state=0)
    p1 = m.ModeloLGBM(n_estimators=80).fit(base, base[m.ALVO].values).predict_proba(X)[:, 1]
    p2 = m.ModeloLGBM(n_estimators=80).fit(base, base[m.ALVO].values).predict_proba(X)[:, 1]
    assert np.array_equal(p1, p2)


def test_limite_movel_so_olha_para_tras():
    """Mudar o risco dos pedidos de um dia não muda o limite daquele dia nem dos anteriores, só dos seguintes."""
    compra = pd.Series(pd.date_range("2018-01-01", periods=4000, freq="6min"))
    p = np.random.default_rng(0).random(4000)
    lim = m.limite_movel(compra, p, "2018-01-06", 3)
    dia = compra.dt.normalize()
    q = np.where(dia == "2018-01-10", 0.99, p)
    lim2 = m.limite_movel(compra, q, "2018-01-06", 3)
    antes = ((dia >= "2018-01-06") & (dia <= "2018-01-10")).values
    assert np.isnan(lim[(dia < "2018-01-06").values]).all()
    assert np.array_equal(lim[antes], lim2[antes])
    assert (lim2[(dia == "2018-01-11").values] > lim[(dia == "2018-01-11").values]).all()


def test_janela_do_limite_recua_quando_ha_poucos_pedidos():
    compra = pd.Series(pd.to_datetime(["2018-01-01"] * 50 + ["2018-01-20"] * 5))
    assert len(m.recentes(compra, "2018-01-21", 3, minimo=5)) == 5
    assert len(m.recentes(compra, "2018-01-21", 3, minimo=40)) == 40
    assert len(m.recentes(compra, "2018-01-21", 3, minimo=900)) == 55
    assert len(m.recentes(compra, "2018-01-20", 3, minimo=5)) == 5  # o próprio dia não entra


def test_alerta_salvo_fica_perto_de_dez_por_cento():
    a = pd.read_csv(os.path.join("saida", "alerta.csv"))
    meta = json.load(open(os.path.join("modelo", "metadados.json"), encoding="utf-8"))
    mov = a[a.regra == f"movel {meta['janela do limite em dias']}"]
    assert len(mov) == 7 and mov["parte em alerta"].between(0.07, 0.13).all()
    assert meta["pedidos no limite"] >= m.MINIMO_LIMITE
