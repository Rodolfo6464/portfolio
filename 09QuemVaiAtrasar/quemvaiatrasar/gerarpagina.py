"""Gera ../AbraAqui.html: a página do projeto com o simulador, que roda o mesmo modelo no navegador.
Uso: python gerarpagina.py (depois de python treinar.py)"""
import base64, json, os
import joblib
import numpy as np
import pandas as pd

import modelo as m

AQUI = os.path.dirname(os.path.abspath(__file__))
REFERENCIA = m.FIM  # históricos de rota e plataforma calculados nesta data
UFS = ["AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
       "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO"]


def num(x):
    x = float(x)
    return None if np.isnan(x) else x


def exportar_logistica(mod):
    pre, coef = mod.pipe["pre"], mod.pipe["modelo"].coef_[0]
    nomes = list(pre.get_feature_names_out())
    pos = {n: i for i, n in enumerate(nomes)}
    numt = pre.named_transformers_["num"]
    numericas = []
    for i, v in enumerate(m.NUMERICAS):
        j = pos["num__" + v]
        numericas.append({"v": v, "mediana": num(numt["imputar"].statistics_[i]), "media": num(numt["escala"].mean_[i]),
                          "escala": num(numt["escala"].scale_[i]), "coef": num(coef[j]), "mz": num(mod.media[j])})
    enc = pre.named_transformers_["cat"]
    categoricas = []
    for i, v in enumerate(m.CATEGORICAS):
        cols = [j for j, n in enumerate(nomes) if n.startswith(f"cat__{v}_")]
        deslocamento = -float(sum(mod.media[j] * coef[j] for j in cols))
        inf = enc.infrequent_categories_[i]
        infreq = set() if inf is None else set(inf)
        col_inf = pos.get(f"cat__{v}_infrequent_sklearn")
        valores = {str(c): float(coef[col_inf] if c in infreq else coef[pos[f"cat__{v}_{c}"]]) for c in enc.categories_[i]}
        padrao = float(coef[col_inf]) if col_inf is not None else 0.0
        categoricas.append({"v": v, "desloc": deslocamento, "valores": valores, "padrao": padrao})
    base = float(mod.pipe["modelo"].intercept_[0] + mod.media @ coef)
    return {"numericas": numericas, "categoricas": categoricas, "base": base}


def exportar_lgbm(mod, X):
    dm = mod.modelo.booster_.dump_model()
    feats = dm["feature_names"]

    def no(n):
        if "leaf_value" in n:
            return [n["leaf_value"], n.get("leaf_count", 0)]
        t = n["threshold"]
        t = [int(c) for c in t.split("||")] if n["decision_type"] == "==" else float(t)
        return [feats.index(n["split_feature"]) if isinstance(n["split_feature"], str) else n["split_feature"],
                t, 1 if n["default_left"] else 0, {"None": 0, "Zero": 1, "NaN": 2}[n["missing_type"]],
                n["internal_count"], no(n["left_child"]), no(n["right_child"])]

    base = float(mod.shap(X.head(1))["base"].iloc[0])
    return {"variaveis": feats, "arvores": [no(t["tree_structure"]) for t in dm["tree_info"]],
            "categorias": {c: list(map(str, mod.categorias[c])) for c in m.CATEGORICAS}, "base": base}


def historicos(d):
    """Rota e plataforma na data de referência, com as mesmas fórmulas do treino."""
    ref = REFERENCIA
    rec14 = d[(d.entrega >= ref - pd.Timedelta(days=14)) & (d.entrega < ref)]
    taxa14 = float(rec14[m.ALVO].mean()); dias14 = float(rec14.dias_entrega.mean())
    rec60 = d[(d.entrega >= ref - pd.Timedelta(days=60)) & (d.entrega < ref)]
    g = rec60.groupby("rota").agg(s=(m.ALVO, "sum"), q=(m.ALVO, "size"), sd=("dias_entrega", "sum"))
    rotas = {}
    for o in UFS:
        for c in UFS:
            r = f"{o}>{c}"
            s, q, sd = (g.loc[r, "s"], g.loc[r, "q"], g.loc[r, "sd"]) if r in g.index else (0, 0, 0.0)
            rotas[r] = [round(float(m.suavizar(s, q, taxa14)), 5), int(q), round(float(m.suavizar(sd, q, dias14, peso=10)), 4)]
    return {"plataforma_taxa_14d": taxa14, "plataforma_dias_14d": dias14, "rotas": rotas,
            "data": (ref - pd.Timedelta(days=1)).strftime("%d/%m/%Y")}


def imagem(nome):
    with open(os.path.join(AQUI, "img", nome), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def dados_modelo(d=None):
    """Tudo o que o simulador precisa, em JSON: parâmetros dos dois modelos e históricos."""
    mod = joblib.load(os.path.join(AQUI, "modelo", "modelo.joblib"))
    meta = json.load(open(os.path.join(AQUI, "modelo", "metadados.json"), encoding="utf-8"))
    d = m.montar_base() if d is None else d
    dados = {"log": exportar_logistica(mod.log), "lgb": exportar_lgbm(mod.lgb, d), "hist": historicos(d),
             "nomes": m.NOMES, "limite": meta["limite alerta"], "variaveis": m.VARIAVEIS, "categoricas": m.CATEGORICAS,
             "categorias": sorted(d.categoria.value_counts().loc[lambda s: s >= 100].index.tolist()),
             "media": float(d[d.compra >= "2018-05-01"][m.ALVO].mean())}
    return dados, meta, mod, d


def principal(saida=os.path.join(AQUI, "..", "AbraAqui.html")):
    dados, meta, mod, d = dados_modelo()
    fx = pd.read_csv(os.path.join(AQUI, "saida", "faixas.csv"))
    fx = fx[fx.modelo == meta["modelo"]].set_index("faixa")
    bt = pd.read_csv(os.path.join(AQUI, "saida", "backtest.csv")).groupby("modelo").mean(numeric_only=True)
    val = pd.read_csv(os.path.join(AQUI, "saida", "validacao.csv")).set_index("modelo")
    imp = pd.read_csv(os.path.join(AQUI, "saida", "importancia.csv"), index_col=0).iloc[:, 0]
    br = lambda x, c=1: f"{x:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    t10 = fx.loc[0.10]
    al = meta["alerta no teste"]
    dec = pd.read_csv(os.path.join(AQUI, "saida", "decis.csv"))
    btt = pd.read_csv(os.path.join(AQUI, "saida", "backtest.csv"))
    ago = btt[(btt.modelo == meta["modelo"]) & (btt.origem == "08/2018")].iloc[0]
    nums = {
        "PREC10": br(t10.precisao * 100), "LIFT10": br(t10.lift), "COB10": br(t10.cobertura * 100, 0),
        "MEDIA": br(dados["media"] * 100), "CUSTO10": br(t10["custo maximo da acao"], 2),
        "CUSTO0": br(m.custo_maximo(dados["media"]), 2), "ROC": br(bt.loc[meta["modelo"], "roc auc"], 2),
        "PRESC": br(bt.loc[meta["modelo"], "pr auc"], 3), "PRLOG": br(bt.loc["logistica", "pr auc"], 3),
        "VALLOG": br(val.loc["logistica", "pr auc"], 3), "VALLGB": br(val.filter(like="lightgbm", axis=0)["pr auc"].max(), 3),
        "VALESC": br(val.loc[meta["modelo"], "pr auc"], 3), "TOP1": m.NOMES[imp.index[0]], "TOP2": m.NOMES[imp.index[1]],
        "TOP3": m.NOMES[imp.index[2]], "PEDIDOS": br(len(d), 0), "DATAHIST": dados["hist"]["data"],
        "LIMITE": br(meta["limite alerta"] * 100), "JANELA": str(meta["janela do limite em dias"]),
        "DATALIM": pd.Timestamp(meta["limite calculado em"]).strftime("%d/%m/%Y"),
        "AMIN": br(al["menor parte"] * 100, 0), "AMAX": br(al["maior parte"] * 100, 0),
        "FMIN": br(al["menor parte com limite fixo"] * 100, 0), "FMAX": br(al["maior parte com limite fixo"] * 100, 0),
        "PRECDIA": br(al["precisao"] * 100), "LIFTDIA": br(al["lift"]), "CUSTODIA": br(al["custo maximo da acao"], 2),
        "PREV10": br(dec.prevista.iloc[-1] * 100), "LIFTAGO": br(ago["lift top 10"]),
    }
    fxa = pd.read_csv(os.path.join(AQUI, "saida", "faixas.csv"))
    tm = pd.read_csv(os.path.join(AQUI, "saida", "taxamensal.csv"))
    tm["periodo"] = ["teste" if f"{s[3:]}-{s[:2]}-01" in m.ORIGENS_TESTE else "validacao" if f"{s[3:]}-{s[:2]}-01" in m.ORIGENS_VALIDACAO
                     else "treino" for s in tm.mes]
    dados["graf"] = {"escolhido": meta["modelo"], "premissas": m.PREMISSAS, "decis": dec.to_dict(orient="records"),
                     "faixas": fxa.to_dict(orient="records"), "backtest": btt[["modelo", "origem", "taxa real", "pedidos teste", "lift top 10",
                                                                              "precisao top 10", "cobertura top 10", "pr auc", "roc auc"]].to_dict(orient="records"),
                     "importancia": [{"v": k, "nome": m.NOMES.get(k, k), "shap": float(x)} for k, x in imp.head(12).items()],
                     "mensal": tm.to_dict(orient="records")}
    html = open(os.path.join(AQUI, "pagina.html"), encoding="utf-8").read()
    for k, v in nums.items():
        html = html.replace("{{" + k + "}}", v)
    html = html.replace("{{GRAFICOS}}", open(os.path.join(AQUI, "graficos.js"), encoding="utf-8").read())
    html = html.replace("{{MOTOR}}", open(os.path.join(AQUI, "motor.js"), encoding="utf-8").read())
    html = html.replace("{{DADOS}}", json.dumps(dados, ensure_ascii=False, separators=(",", ":")))
    with open(saida, "w", encoding="utf-8") as f:
        f.write(html)
    return dados


if __name__ == "__main__":
    principal()
    print("AbraAqui.html gerado")
