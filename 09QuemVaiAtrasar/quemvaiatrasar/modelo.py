"""Funções do projeto: base com dados da hora da compra, histórico sem vazamento, modelos, métricas e decisão por custo."""
import os
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
import lightgbm as lgb

SEMENTE = 42

# arquivos da Olist: nome oficial do Kaggle ou o mesmo nome sem "_"
ARQUIVOS = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
}
PASTAS_DADOS = ["dados", os.path.join("..", "..", "02CustoDoAtraso", "custodoatraso", "dados")]

# backtest mensal: em cada origem, treina com os pedidos já entregues antes dela e testa nas compras do mês
ORIGENS_VALIDACAO = ["2018-02-01", "2018-03-01", "2018-04-01"]  # escolha de hiperparâmetros e da regra
ORIGENS_TESTE = ["2018-05-01", "2018-06-01", "2018-07-01", "2018-08-01"]  # avaliação final, sem ajustes
FIM = pd.Timestamp("2018-09-01")

# premissas hipotéticas: quanto custa um atraso e quanto dele a ação preventiva evita
PREMISSAS = {"custo do atraso": 50.0, "eficacia": 0.30}
FAIXA_ALERTA = 0.10  # parte dos pedidos que a operação consegue tratar
JANELAS_LIMITE = [3, 7, 14, 30]  # dias de pedidos recentes que definem o limite; a validação escolhe
MINIMO_LIMITE = 300  # com menos pedidos que isso na janela, ela recua até completar
FAIXAS_RISCO = [0.02, 0.05, 0.10, 0.20]  # agir nos k% de pedidos de maior risco

CATEGORICAS = ["uf_cliente", "uf_vendedor", "categoria", "pagamento"]
NUMERICAS = [
    "prazo_prometido", "prazo_vendedor", "dia_semana", "hora", "mesma_uf",
    "preco", "frete", "frete_razao", "itens", "vendedores", "peso_g", "volume_cm3", "parcelas",
    "vendedor_taxa", "vendedor_entregas", "vendedor_taxa_60d", "rota_taxa_60d", "rota_entregas_60d",
    "rota_dias_60d", "folga", "folga_plataforma", "plataforma_taxa_14d", "plataforma_dias_14d",
]
VARIAVEIS = CATEGORICAS + NUMERICAS
ALVO = "atrasou"
NOMES = {  # rótulos legíveis das variáveis
         "categoria": "categoria", "pagamento": "forma de pagamento", "preco": "preço", "frete": "frete",
         "itens": "itens", "vendedores": "vendedores", "parcelas": "parcelas", "hora": "hora da compra",
         "prazo_prometido": "prazo prometido", "prazo_vendedor": "prazo do vendedor", "mesma_uf": "mesma UF",
         "uf_cliente": "UF do cliente", "uf_vendedor": "UF do vendedor", "frete_razao": "frete / preço",
         "peso_g": "peso", "volume_cm3": "volume", "vendedor_taxa": "atraso do vendedor",
         "vendedor_entregas": "entregas do vendedor", "vendedor_taxa_60d": "atraso do vendedor (60 dias)",
         "rota_taxa_60d": "atraso da rota (60 dias)", "rota_entregas_60d": "entregas da rota (60 dias)",
         "rota_dias_60d": "dias de entrega da rota (60 dias)", "folga": "folga do prazo sobre a rota",
         "folga_plataforma": "folga do prazo sobre a média", "plataforma_taxa_14d": "atraso geral (14 dias)",
         "plataforma_dias_14d": "dias de entrega geral (14 dias)", "dia_semana": "dia da semana"}


def ns(s):
    """Datas em nanossegundos, qualquer que seja a resolução guardada pelo pandas."""
    return np.asarray(pd.to_datetime(s).values.astype("datetime64[ns]")).astype("int64")


def achar_pasta(pastas=PASTAS_DADOS):
    """Primeira pasta que tem os arquivos da Olist (nome oficial ou sem '_')."""
    for p in pastas:
        nome = ARQUIVOS["orders"]
        if os.path.exists(os.path.join(p, nome)) or os.path.exists(os.path.join(p, nome.replace("_", ""))):
            return p
    raise FileNotFoundError("dados da Olist não encontrados; veja dados/LEIAME.md")


def ler(pasta, chave):
    nome = ARQUIVOS[chave]
    for n in (nome, nome.replace("_", "")):
        p = os.path.join(pasta, n)
        if os.path.exists(p):
            return pd.read_csv(p, encoding="utf-8-sig")
    raise FileNotFoundError(nome)


def montar_pedidos(pasta):
    """Um registro por pedido entregue, só com o que se sabe na hora da compra, mais o alvo."""
    o = ler(pasta, "orders")
    for c in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
        o[c] = pd.to_datetime(o[c])
    o = o[(o.order_status == "delivered") & o.order_delivered_customer_date.notna()].copy()
    o[ALVO] = (o.order_delivered_customer_date.dt.normalize() > o.order_estimated_delivery_date.dt.normalize()).astype(int)

    it = ler(pasta, "items").merge(ler(pasta, "products"), on="product_id", how="left")
    it = it.merge(ler(pasta, "sellers")[["seller_id", "seller_state"]], on="seller_id", how="left")
    it["shipping_limit_date"] = pd.to_datetime(it.shipping_limit_date)
    it["volume"] = it.product_length_cm * it.product_height_cm * it.product_width_cm
    agg = it.groupby("order_id").agg(
        preco=("price", "sum"), frete=("freight_value", "sum"), itens=("order_item_id", "count"),
        vendedores=("seller_id", "nunique"), peso_g=("product_weight_g", "sum"), volume_cm3=("volume", "sum"),
        limite_envio=("shipping_limit_date", "max"))
    principal = (it.sort_values(["order_id", "price"], ascending=[True, False]).drop_duplicates("order_id")
                 .set_index("order_id")[["seller_id", "seller_state", "product_category_name"]])
    pg = ler(pasta, "payments").sort_values("payment_value", ascending=False).drop_duplicates("order_id")
    pg = pg.set_index("order_id")[["payment_type", "payment_installments"]]
    cli = ler(pasta, "customers").set_index("customer_id")["customer_state"]

    d = o.join(agg, on="order_id", how="inner").join(principal, on="order_id").join(pg, on="order_id")
    d["uf_cliente"] = d.customer_id.map(cli)
    t = d.order_purchase_timestamp
    d = d.assign(
        uf_vendedor=d.seller_state, categoria=d.product_category_name.fillna("sem categoria"),
        pagamento=d.payment_type.fillna("outro"), parcelas=d.payment_installments.fillna(1),
        prazo_prometido=(d.order_estimated_delivery_date - t).dt.total_seconds() / 86400,
        prazo_vendedor=(d.limite_envio - t).dt.total_seconds() / 86400,
        dia_semana=t.dt.dayofweek, hora=t.dt.hour,
        frete_razao=d.frete / d.preco.clip(lower=1),
    )
    d["mesma_uf"] = (d.uf_cliente == d.uf_vendedor).astype(int)
    d["rota"] = d.uf_vendedor.fillna("?") + ">" + d.uf_cliente.fillna("?")
    d = d.rename(columns={"order_id": "pedido", "order_purchase_timestamp": "compra",
                          "order_delivered_customer_date": "entrega"})
    d = d[(d.compra >= "2017-01-01") & (d.compra < FIM)]
    return d.sort_values("compra").reset_index(drop=True)


def janela(d, valor, chave=None, dias=None):
    """Soma e contagem de `valor` nas entregas concluídas antes de cada compra (opcionalmente nos últimos `dias`),
    por grupo. Só entra o que já tinha sido entregue na hora da compra: nada do futuro."""
    soma, qtd = np.zeros(len(d)), np.zeros(len(d))
    grupos = [(None, d)] if chave is None else d.groupby(chave, sort=False)
    for _, g in grupos:
        e = g.sort_values("entrega")
        te = ns(e.entrega)
        cs = np.concatenate([[0.0], np.cumsum(e[valor].values)])
        tc = ns(g.compra)
        fim = np.searchsorted(te, tc, side="left")
        ini = np.zeros_like(fim) if dias is None else np.searchsorted(te, tc - np.int64(dias * 86400 * 10**9), side="left")
        pos = d.index.get_indexer(g.index)
        soma[pos], qtd[pos] = cs[fim] - cs[ini], fim - ini
    return soma, qtd


def suavizar(soma, qtd, referencia, peso=20):
    """Média do grupo puxada para a referência quando há poucas entregas."""
    return (soma + peso * referencia) / (qtd + peso)


def montar_base(pasta=None):
    d = montar_pedidos(pasta or achar_pasta())
    d["dias_entrega"] = (d.entrega - d.compra).dt.total_seconds() / 86400
    s, q = janela(d, ALVO, dias=14)
    d["plataforma_taxa_14d"] = np.where(q > 0, s / np.maximum(q, 1), np.nan)
    geral = np.nan_to_num(d.plataforma_taxa_14d.values, nan=0.05)
    s, q = janela(d, "dias_entrega", dias=14)
    d["plataforma_dias_14d"] = np.where(q > 0, s / np.maximum(q, 1), np.nan)
    pdias = np.nan_to_num(d.plataforma_dias_14d.values, nan=12.0)
    s, q = janela(d, ALVO, "seller_id")
    d["vendedor_taxa"], d["vendedor_entregas"] = suavizar(s, q, geral), q
    s, q = janela(d, ALVO, "seller_id", dias=60)
    d["vendedor_taxa_60d"] = suavizar(s, q, d.vendedor_taxa.values)
    s, q = janela(d, ALVO, "rota", dias=60)
    d["rota_taxa_60d"], d["rota_entregas_60d"] = suavizar(s, q, geral), q
    s, q = janela(d, "dias_entrega", "rota", dias=60)
    d["rota_dias_60d"] = suavizar(s, q, pdias, peso=10)
    d["folga"] = d.prazo_prometido - d.rota_dias_60d
    d["folga_plataforma"] = d.prazo_prometido - pdias
    return d


def preparar(X):
    """Tipos que os dois modelos esperam."""
    X = X[VARIAVEIS].copy()
    for c in CATEGORICAS:
        X[c] = X[c].fillna("?").astype(str)
    for c in NUMERICAS:
        X[c] = pd.to_numeric(X[c], errors="coerce").astype(float)
    return X


class ModeloLogistico:
    """Regressão logística com imputação, padronização e one-hot; explica cada previsão pela contribuição linear
    (coeficiente x desvio da média do treino), que é o SHAP exato de um modelo linear."""

    def __init__(self, C=0.5):
        self.C = C

    def fit(self, X, y):
        num = Pipeline([("imputar", SimpleImputer(strategy="median")), ("escala", StandardScaler())])
        pre = ColumnTransformer([("num", num, NUMERICAS),
                                 ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=50), CATEGORICAS)],
                                sparse_threshold=0)
        self.pipe = Pipeline([("pre", pre), ("modelo", LogisticRegression(max_iter=3000, C=self.C))])
        self.pipe.fit(preparar(X), y)
        Z = self.pipe["pre"].transform(preparar(X))
        self.media = Z.mean(axis=0)
        nomes = self.pipe["pre"].get_feature_names_out()
        self.grupo = [n.split("__", 1)[1] if n.startswith("num__") else
                      next(c for c in CATEGORICAS if n.split("__", 1)[1].startswith(c + "_")) for n in nomes]
        return self

    def predict_proba(self, X):
        return self.pipe.predict_proba(preparar(X))

    def shap(self, X):
        Z = self.pipe["pre"].transform(preparar(X))
        coef = self.pipe["modelo"].coef_[0]
        c = pd.DataFrame((Z - self.media) * coef, index=X.index).T.groupby(np.array(self.grupo)).sum().T
        c = c.reindex(columns=VARIAVEIS, fill_value=0.0)
        c["base"] = self.pipe["modelo"].intercept_[0] + float(self.media @ coef)
        return c


class ModeloLGBM:
    """LightGBM com categorias fixadas no treino; explica cada previsão com valores SHAP (TreeSHAP do LightGBM)."""
    PARAMS = dict(objective="binary", learning_rate=0.03, num_leaves=31, min_child_samples=80,
                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
                  n_estimators=600, random_state=SEMENTE, verbose=-1, n_jobs=2, deterministic=True,
                  force_row_wise=True)

    def __init__(self, **params):
        self.params = {**self.PARAMS, **params}

    def _cat(self, X):
        X = preparar(X)
        for c in CATEGORICAS:
            X[c] = pd.Categorical(X[c], categories=self.categorias[c])
        return X

    def fit(self, X, y):
        X = preparar(X)
        self.categorias = {c: sorted(X[c].unique()) for c in CATEGORICAS}
        self.modelo = lgb.LGBMClassifier(**self.params).fit(self._cat(X), y)
        return self

    def predict_proba(self, X):
        return self.modelo.predict_proba(self._cat(X))

    def shap(self, X):
        """Contribuição de cada variável para a previsão em log-odds; a última coluna é a base."""
        c = self.modelo.predict(self._cat(X), pred_contrib=True)
        return pd.DataFrame(c, columns=VARIAVEIS + ["base"], index=X.index)


def recorte(d, origem):
    """Treino: pedidos entregues antes da origem (o alvo já era conhecido). Teste: compras no mês da origem."""
    origem = pd.Timestamp(origem)
    treino = d[d.entrega < origem]
    teste = d[(d.compra >= origem) & (d.compra < origem + pd.offsets.MonthBegin(1))]
    return treino, teste


def metricas(y, p):
    y, p = np.asarray(y), np.asarray(p)
    out = {"pr auc": average_precision_score(y, p), "roc auc": roc_auc_score(y, p),
           "brier": brier_score_loss(y, p), "taxa real": float(y.mean()), "media prevista": float(p.mean())}
    for k in FAIXAS_RISCO:
        out.update({f"{key} top {int(k * 100)}": v for key, v in topk(y, p, k).items()})
    return out


def topk(y, p, k):
    """Precisão, cobertura e lift ao agir nos k% de pedidos de maior risco."""
    y, p = np.asarray(y), np.asarray(p)
    n = max(int(round(len(p) * k)), 1)
    idx = np.argsort(-p, kind="stable")[:n]
    prec = float(y[idx].mean())
    return {"precisao": prec, "cobertura": float(y[idx].sum() / max(y.sum(), 1)), "lift": prec / max(y.mean(), 1e-9)}


def custo_maximo(precisao, premissas=PREMISSAS):
    """Custo por pedido até o qual a ação se paga: precisão x eficácia x custo do atraso."""
    return precisao * premissas["eficacia"] * premissas["custo do atraso"]


def limite_recente(p, faixa=FAIXA_ALERTA):
    """Corte que separa os `faixa` pedidos de maior risco entre os recentes. Não usa o alvo."""
    return float(np.quantile(np.asarray(p, dtype=float), 1 - faixa))


def recentes(compra, ate, dias, minimo=MINIMO_LIMITE):
    """Posições dos pedidos feitos nos `dias` antes de `ate`, ou dos últimos `minimo` se a janela tiver menos."""
    c = ns(compra)
    ordem = np.argsort(c, kind="stable")
    c = c[ordem]
    ate = pd.Timestamp(ate)
    fim = np.searchsorted(c, ns([ate])[0], side="left")
    ini = np.searchsorted(c, ns([ate - pd.Timedelta(days=dias)])[0], side="left")
    return ordem[max(min(ini, fim - minimo), 0):fim]


def limite_movel(compra, p, inicio, dias, faixa=FAIXA_ALERTA):
    """Limite de cada pedido a partir de `inicio`, recalculado por dia com os riscos previstos dos pedidos feitos
    nos `dias` anteriores. Só olha para trás, então pode ser usado no momento da compra."""
    p = np.asarray(p, dtype=float)
    dia = pd.DatetimeIndex(compra).normalize()
    lim = {}
    for a in dia[dia >= pd.Timestamp(inicio)].unique():
        antes = p[recentes(compra, a, dias)]
        lim[a] = limite_recente(antes, faixa) if len(antes) else np.inf
    return np.array([lim.get(a, np.nan) for a in dia])


class ModeloCombinado:
    """Média, em log-odds, da regressão logística e do LightGBM. As contribuições também são a média das duas."""

    def __init__(self, C=0.5, **params):
        self.log, self.lgb = ModeloLogistico(C), ModeloLGBM(**params)

    def fit(self, X, y):
        self.log.fit(X, y); self.lgb.fit(X, y)
        return self

    def predict_proba(self, X):
        z = (logit(self.log.predict_proba(X)[:, 1]) + logit(self.lgb.predict_proba(X)[:, 1])) / 2
        p = 1 / (1 + np.exp(-z))
        return np.column_stack([1 - p, p])

    def shap(self, X):
        return (self.log.shap(X) + self.lgb.shap(X)) / 2


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))
