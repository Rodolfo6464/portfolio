"""Testes de atraso.py, das consultas SQL e do notebook. Rodar: python -m pytest -q"""
import os, sys, shutil, sqlite3
import numpy as np
import pandas as pd
import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import atraso as at


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    cwd = os.getcwd(); os.chdir(RAIZ)
    c = at.carregar_banco("dados", str(tmp_path_factory.mktemp("db") / "t.db"))
    os.chdir(cwd)
    yield c
    c.close()


@pytest.fixture
def mini():
    """Banco pequeno com casos conhecidos para testar as consultas SQL."""
    c = sqlite3.connect(":memory:")
    pd.DataFrame({"order_id": ["o1", "o2", "o3", "o4"], "customer_id": ["c1", "c2", "c3", "c4"],
                  "order_status": ["delivered", "delivered", "delivered", "canceled"],
                  "order_purchase_timestamp": ["2017-03-01 10:00:00", "2017-04-01 10:00:00", "2017-03-05 10:00:00", "2017-05-01 10:00:00"],
                  "order_delivered_customer_date": ["2017-03-15 09:00:00", "2017-04-20 18:00:00", "2017-03-10 08:00:00", None],
                  "order_estimated_delivery_date": ["2017-03-20 00:00:00", "2017-04-15 00:00:00", "2017-03-10 00:00:00", "2017-05-20 00:00:00"]}).to_sql("orders", c, index=False)
    pd.DataFrame({"customer_id": ["c1", "c2", "c3", "c4"], "customer_unique_id": ["u1", "u1", "u2", "u2"],
                  "customer_state": ["SP", "SP", "RJ", "RJ"]}).to_sql("customers", c, index=False)
    pd.DataFrame({"order_id": ["o1", "o1", "o2", "o3"], "order_item_id": [1, 2, 1, 1], "product_id": ["p1", "p2", "p1", "p2"],
                  "seller_id": ["s1", "s2", "s1", "s2"], "price": [50.0, 80.0, 40.0, 30.0], "freight_value": [10.0, 5.0, 8.0, 7.0]}).to_sql("order_items", c, index=False)
    pd.DataFrame({"product_id": ["p1", "p2"], "product_category_name": ["cama", "esporte"]}).to_sql("products", c, index=False)
    pd.DataFrame({"product_category_name": ["cama"], "product_category_name_english": ["bed"]}).to_sql("category_translation", c, index=False)
    pd.DataFrame({"seller_id": ["s1", "s2"], "seller_state": ["SP", "MG"]}).to_sql("sellers", c, index=False)
    pd.DataFrame({"review_id": ["r1", "r2", "r3", "r4"], "order_id": ["o1", "o2", "o2", "o3"], "review_score": [5, 1, 2, 4],
                  "review_answer_timestamp": ["2017-03-16", "2017-04-21", "2017-04-25", "2017-03-11"]}).to_sql("reviews", c, index=False)
    pd.DataFrame({"order_id": ["o1", "o2", "o3"], "payment_value": [145.0, 48.0, 37.0]}).to_sql("payments", c, index=False)
    for f in at.SQL:
        c.executescript(open(os.path.join(RAIZ, "sql", f), encoding="utf-8").read())
    return c


# ---------- consultas SQL ----------
def test_base_pedido_atraso_e_itens(mini):
    b = pd.read_sql("SELECT * FROM base_pedido ORDER BY order_id", mini).set_index("order_id")
    assert list(b.index) == ["o1", "o2", "o3"]                 # cancelado fora
    assert b.loc["o1", "atraso_dias"] == -5                     # entregou 15/03, prometido 20/03
    assert b.loc["o2", "atraso_dias"] == 5                      # entregou 20/04, prometido 15/04
    assert b.loc["o3", "atraso_dias"] == 0                      # mesmo dia (ignora a hora)
    assert b.loc["o1", "itens"] == 2 and b.loc["o1", "valor_produtos"] == 130
    assert b.loc["o1", "seller_id"] == "s2"                     # item de maior valor
    assert b.loc["o1", "categoria"] == "esporte" and b.loc["o2", "categoria"] == "bed"
    assert b.loc["o1", "rota"] == "MG>SP"


def test_base_pedido_usa_ultima_avaliacao(mini):
    assert pd.read_sql("SELECT nota FROM base_pedido WHERE order_id = 'o2'", mini).nota[0] == 2


def test_base_cliente_recompra_por_customer_unique_id(mini):
    c = pd.read_sql("SELECT * FROM base_cliente", mini).set_index("customer_unique_id")
    assert c.loc["u1", "primeiro_pedido"] == "o1" and c.loc["u1", "pedidos"] == 2
    assert c.loc["u1", "recompra_180d"] == 1 and c.loc["u1", "dias_ate_recompra"] == 31
    assert c.loc["u2", "pedidos"] == 1 and c.loc["u2", "recompra_180d"] == 0   # o4 cancelado não conta


def test_coorte(mini):
    co = pd.read_sql("SELECT * FROM coorte", mini)
    m = co[(co.coorte == "2017-03")].set_index("mes_relativo")
    assert m.loc[0, "clientes"] == 2 and m.loc[1, "clientes"] == 1 and m.loc[1, "taxa"] == 0.5


def test_rotas_acumulado(mini):
    r = pd.read_sql("SELECT * FROM rotas ORDER BY posicao", mini)
    assert r.atrasados.sum() == 1 and r.pct_acumulado.iloc[-1] == pytest.approx(1)


# ---------- base real ----------
def test_relacionamentos_sem_orfaos(con):
    rel = at.checar_relacionamentos(con)
    for k in ["pedidos sem cliente", "itens sem pedido", "itens sem produto", "itens sem vendedor",
              "avaliações sem pedido", "pagamentos sem pedido", "pedidos com order_id repetido", "base_pedido com order_id repetido"]:
        assert rel[k] == 0, k
    assert rel["clientes únicos (customer_unique_id)"] < rel["customer_id distintos"]   # customer_id muda a cada pedido


def test_base_real_sem_pontas_e_so_entregues(con):
    b = pd.read_sql("SELECT mes_compra, data_entrega FROM base_pedido", con)
    assert b.mes_compra.min() == "2017-01" and b.mes_compra.max() == "2018-08"
    assert b.data_entrega.notna().all()


def test_contagens_conferem_com_csv(con):
    o = pd.read_csv(at.achar(os.path.join(RAIZ, "dados"), at.ARQUIVOS["orders"]))
    assert con.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == len(o)
    assert con.execute("SELECT SUM(payment_value) FROM payments").fetchone()[0] == pytest.approx(
        pd.read_csv(at.achar(os.path.join(RAIZ, "dados"), at.ARQUIVOS["payments"])).payment_value.sum())


# ---------- funções ----------
def test_achar_aceita_nome_oficial_e_sem_sublinhado(tmp_path):
    (tmp_path / "olistordersdataset.csv").write_text("x")
    assert at.achar(tmp_path, "olist_orders_dataset.csv").endswith("olistordersdataset.csv")
    with pytest.raises(FileNotFoundError):
        at.achar(tmp_path, "olist_sellers_dataset.csv")


def test_faixa_atraso_limites():
    f = at.faixa_atraso(pd.Series([-10, 0, 1, 3, 4, 7, 8, 14, 15, 60]))
    assert list(f) == [at.FAIXAS[0]] * 2 + [at.FAIXAS[1]] * 2 + [at.FAIXAS[2]] * 2 + [at.FAIXAS[3]] * 2 + [at.FAIXAS[4]] * 2


def test_efeito_estratificado_recupera_diferenca():
    rng = np.random.default_rng(0)
    n = 4000
    d = pd.DataFrame({"uf_cliente": rng.choice(["SP", "RJ"], n), "categoria": rng.choice(["a", "b"], n),
                      "frete_faixa": rng.choice(["x", "y"], n), "atraso_dias": rng.choice([-5, 5], n, p=[0.8, 0.2])})
    d["nota"] = 4.5 - 2 * (d.atraso_dias > 0) + 0.3 * (d.uf_cliente == "SP") + rng.normal(0, 0.1, n)
    assert at.efeito_estratificado(d)["diferença de nota"] == pytest.approx(-2, abs=0.05)


def test_regressao_recupera_efeito():
    rng = np.random.default_rng(1)
    n = 3000
    dias = rng.choice([-5, 2, 5, 10, 20], n, p=[0.6, 0.1, 0.1, 0.1, 0.1])
    efeito = {-5: 0, 2: -1, 5: -2, 10: -2.5, 20: -2.5}
    d = pd.DataFrame({"atraso_dias": dias, "uf_cliente": rng.choice(["SP", "RJ", "MG"], n), "categoria": rng.choice(list("abc"), n),
                      "peso_frete": rng.uniform(0.05, 0.4, n), "valor_produtos": rng.uniform(20, 500, n)})
    d["nota"] = 4.3 + d.atraso_dias.map(efeito) + rng.normal(0, 0.2, n)
    coef, _ = at.regressao_nota(d)
    assert coef.loc["4 a 7 dias", "coeficiente"] == pytest.approx(-2, abs=0.05)
    assert (coef["inf 95"] < coef.coeficiente).all() and (coef.coeficiente < coef["sup 95"]).all()


def test_proporcoes():
    p, lo, hi = at.taxa_com_intervalo(50, 1000)
    assert p == 0.05 and lo < 0.05 < hi
    d, lo, hi, pv = at.diferenca_proporcoes(100, 1000, 50, 1000)
    assert d == pytest.approx(0.05) and lo > 0 and pv < 0.001
    assert at.diferenca_proporcoes(50, 1000, 50, 1000)[3] == pytest.approx(1)


def test_cenarios():
    c = at.cenarios(1000, (0.01, -0.002, 0.02), 100, 1.5, reducoes=(0.5,))
    assert c.loc[0, "receita base (R$)"] == pytest.approx(500 * 0.01 * 100 * 1.5)
    assert c.loc[0, "receita pessimista (R$)"] == 0                         # diferença negativa vira zero
    assert c.loc[0, "receita otimista (R$)"] > c.loc[0, "receita base (R$)"]


def test_rfm_segmentos(con):
    r = at.rfm(con)
    assert r.customer_unique_id.is_unique
    assert set(r.segmento) <= {"recorrente ativo", "recorrente inativo", "novo de alto valor", "novo", "alto valor em risco", "inativo"}
    assert (r[r.frequencia > 1].segmento.str.startswith("recorrente")).all()


# ---------- notebook inteiro ----------
@pytest.mark.slow
def test_notebook_roda_do_zero(tmp_path):
    import nbformat
    from nbclient import NotebookClient
    for item in ["dados", "sql", "atraso.py", "custodoatraso.ipynb"]:
        src = os.path.join(RAIZ, item)
        (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, tmp_path / item)
    nb = nbformat.read(tmp_path / "custodoatraso.ipynb", 4)
    for c in nb.cells:
        if c.cell_type == "code":
            c.outputs = []
    NotebookClient(nb, timeout=1800, kernel_name="python3", resources={"metadata": {"path": str(tmp_path)}}).execute()
    assert not [o for c in nb.cells if c.cell_type == "code" for o in c.outputs if o.output_type == "error"]
    assert len(os.listdir(tmp_path / "img")) == 11
