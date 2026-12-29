"""Backtest mensal dos modelos, escolha pela validação, avaliação no teste, registro no MLflow,
modelo final para a API, tabelas e gráficos. Uso: python treinar.py"""
import json, os, warnings
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow

import modelo as m

warnings.filterwarnings("ignore", category=UserWarning)
AZUL, LARANJA, ESCURO, CINZA = "#2a78d6", "#eb6834", "#1f3a5f", "#b8c2cc"
# candidatos: regressão logística, quatro LightGBM e a média de cada LightGBM com a logística
LGBM = {
    "lightgbm 1": {"num_leaves": 31, "learning_rate": 0.03, "n_estimators": 500},
    "lightgbm 2": {"num_leaves": 31, "learning_rate": 0.02, "n_estimators": 800, "colsample_bytree": 0.6},
    "lightgbm 3": {"num_leaves": 15, "learning_rate": 0.02, "n_estimators": 400, "min_child_samples": 400,
                   "colsample_bytree": 0.5, "reg_lambda": 10},
    "lightgbm 4": {"num_leaves": 4, "learning_rate": 0.05, "n_estimators": 400, "min_child_samples": 200},
}
CONFIGS = {"logistica": ("logistica", {"C": 0.5}), **{k: ("lightgbm", v) for k, v in LGBM.items()},
           **{f"combinado {k[-1]}": ("combinado", {"C": 0.5, **v}) for k, v in LGBM.items()}}
NOMES = m.NOMES


def rotulo(nome):
    return {"logistica": "regressão logística", "lightgbm": "LightGBM", "combinado": "logística + LightGBM"}[CONFIGS[nome][0]]


def br(x, casas=1):
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def novo(nome):
    tipo, cfg = CONFIGS[nome]
    if tipo == "logistica":
        return m.ModeloLogistico(**cfg)
    return m.ModeloLGBM(**cfg) if tipo == "lightgbm" else m.ModeloCombinado(**cfg)


def ajustar(nome, treino):
    return novo(nome).fit(treino, treino[m.ALVO].values)


def prever(nome, mod, X):
    return mod.predict_proba(X)[:, 1]


def backtest(d, nome, origens, shap=False):
    """Uma linha por origem com as métricas e as previsões fora da amostra."""
    linhas, prev, contrib = [], [], []
    for o in origens:
        tr, te = m.recorte(d, o)
        mod = ajustar(nome, tr)
        p = prever(nome, mod, te)
        linhas.append({"modelo": nome, "origem": pd.Timestamp(o).strftime("%m/%Y"), "pedidos treino": len(tr),
                       "pedidos teste": len(te), **m.metricas(te[m.ALVO].values, p)})
        prev.append(pd.DataFrame({"pedido": te.pedido.values, "mes": pd.Timestamp(o).strftime("%m/%Y"),
                                  "y": te[m.ALVO].values, "p": p}))
        if shap:
            contrib.append(mod.shap(te).drop(columns="base"))
    return pd.DataFrame(linhas), pd.concat(prev, ignore_index=True), (pd.concat(contrib) if shap else None)


def resumo(tab):
    cols = ["pr auc", "roc auc", "brier", "lift top 10", "precisao top 10", "cobertura top 10"]
    return tab[cols].mean()


def por_faixa(prev, ks):
    """Precisão ao agir nos k% de maior risco de cada mês, somando os meses."""
    linhas = []
    for k in ks:
        acertos = alertas = 0
        for _, g in prev.groupby("mes"):
            n = max(int(round(len(g) * k)), 1)
            top = g.nlargest(n, "p")
            acertos += top.y.sum(); alertas += n
        prec = acertos / alertas
        linhas.append({"faixa": k, "alertas": alertas, "precisao": prec, "lift": prec / prev.y.mean(),
                       "cobertura": acertos / prev.y.sum(), "custo maximo da acao": m.custo_maximo(prec)})
    return pd.DataFrame(linhas)


def testar_alerta(d, nome, origens, periodo):
    """Parte dos pedidos que entra no alerta em cada mês, com limite fixo (calculado uma vez, nos 30 dias antes do mês)
    e com limite móvel (recalculado todo dia)."""
    linhas = []
    for o in map(pd.Timestamp, origens):
        tr, te = m.recorte(d, o)
        mod = ajustar(nome, tr)
        j = d[(d.compra >= o - pd.Timedelta(days=max(m.JANELAS_LIMITE))) & (d.compra <= te.compra.max())]
        p = prever(nome, mod, j)
        mes = (j.compra >= o).values
        y = j[m.ALVO].values[mes]
        limites = {"fixo": np.full(mes.sum(), m.limite_recente(p[~mes]))}
        limites.update({f"movel {k}": m.limite_movel(j.compra, p, o, k)[mes] for k in m.JANELAS_LIMITE})
        for regra, lim in limites.items():
            a = p[mes] >= lim
            linhas.append({"periodo": periodo, "mes": o.strftime("%m/%Y"), "regra": regra, "pedidos": len(y),
                           "alertas": int(a.sum()), "parte em alerta": float(a.mean()), "atrasos": int(y.sum()),
                           "atrasos em alerta": int(y[a].sum())})
    return pd.DataFrame(linhas)


def principal(pasta_dados=None, saida="saida", img="img", pasta_modelo="modelo", mlflow_uri="sqlite:///mlflow.db"):
    for p in (saida, img, pasta_modelo):
        os.makedirs(p, exist_ok=True)
    d = m.montar_base(pasta_dados)
    mlflow.set_tracking_uri(mlflow_uri)
    mlflow.set_experiment("quemvaiatrasar")

    # 1. validação: escolhe a configuração do LightGBM pelo PR AUC médio
    val = []
    for nome, (tipo, cfg) in CONFIGS.items():
        tab, _, _ = backtest(d, nome, m.ORIGENS_VALIDACAO)
        r = resumo(tab)
        with mlflow.start_run(run_name=f"validacao {nome}"):
            mlflow.log_params({"modelo": tipo, **cfg, "origens": ",".join(m.ORIGENS_VALIDACAO)})
            mlflow.log_metrics({k.replace(" ", "_"): float(v) for k, v in r.items()})
        val.append({"modelo": nome, "tipo": tipo, "config": json.dumps(cfg), **r.to_dict()})
    val = pd.DataFrame(val)
    val.to_csv(os.path.join(saida, "validacao.csv"), index=False)
    escolhido = val.sort_values("pr auc", ascending=False).modelo.iloc[0]  # só a validação decide

    # 2. teste: logística e LightGBM escolhido, nas origens que não foram usadas para escolher nada
    tl, pl, _ = backtest(d, "logistica", m.ORIGENS_TESTE)
    tg, pg, contrib = backtest(d, escolhido, m.ORIGENS_TESTE, shap=True)
    teste = pd.concat([tl, tg], ignore_index=True)
    teste.to_csv(os.path.join(saida, "backtest.csv"), index=False)
    with mlflow.start_run(run_name=f"teste {escolhido}"):
        mlflow.log_params({"modelo": escolhido, **CONFIGS[escolhido][1], "origens": ",".join(m.ORIGENS_TESTE)})
        mlflow.log_metrics({k.replace(" ", "_"): float(v) for k, v in resumo(tg).items()})

    ks = [0.01, 0.02, 0.05, 0.10, 0.15, 0.20, 0.30]
    fg, fl = por_faixa(pg, ks), por_faixa(pl, ks)
    faixas = pd.concat([fg.assign(modelo=escolhido), fl.assign(modelo="logistica")])
    faixas.to_csv(os.path.join(saida, "faixas.csv"), index=False)

    pg["decil"] = pg.groupby("mes").p.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False) + 1)
    decis = pg.groupby("decil").agg(prevista=("p", "mean"), real=("y", "mean"), pedidos=("y", "size"))
    decis.to_csv(os.path.join(saida, "decis.csv"))
    imp = contrib.abs().mean().sort_values(ascending=False).rename("media abs shap")
    imp.to_csv(os.path.join(saida, "importancia.csv"), header=True)

    mensal = d.groupby(d.compra.dt.to_period("M"))[m.ALVO].agg(["mean", "size"]).reset_index()
    mensal.columns = ["mes", "taxa", "pedidos"]
    mensal["mes"] = mensal.mes.dt.strftime("%m/%Y")
    mensal.to_csv(os.path.join(saida, "taxamensal.csv"), index=False)

    # 3. limite do alerta: a validação escolhe a janela que mantém a parte em alerta mais perto de 10%
    alerta = pd.concat([testar_alerta(d, escolhido, m.ORIGENS_VALIDACAO, "validacao"),
                        testar_alerta(d, escolhido, m.ORIGENS_TESTE, "teste")], ignore_index=True)
    alerta.to_csv(os.path.join(saida, "alerta.csv"), index=False)
    v = alerta[(alerta.periodo == "validacao") & (alerta.regra != "fixo")]
    desvio = (v["parte em alerta"] - m.FAIXA_ALERTA).abs().groupby(v.regra).mean()
    janela = int(desvio.idxmin().split()[-1])
    am = alerta[(alerta.periodo == "teste") & (alerta.regra == f"movel {janela}")]
    af = alerta[(alerta.periodo == "teste") & (alerta.regra == "fixo")]
    precisao = am["atrasos em alerta"].sum() / am.alertas.sum()
    media = am.atrasos.sum() / am.pedidos.sum()

    # 4. modelo final, como estaria em produção na data de corte: treina só com o que já tinha sido entregue
    final = ajustar(escolhido, d[d.entrega < m.FIM])
    recente = d.iloc[m.recentes(d.compra, m.FIM, janela)]
    limite = m.limite_recente(prever(escolhido, final, recente))
    r = resumo(tg)
    meta = {"modelo": escolhido, "tipo": CONFIGS[escolhido][0], "config": CONFIGS[escolhido][1], "limite alerta": limite, "faixa alerta": m.FAIXA_ALERTA,
            "janela do limite em dias": janela, "limite calculado em": str(m.FIM.date()),
            "pedidos no limite": int(len(recente)),
            "alerta no teste": {"menor parte": round(float(am["parte em alerta"].min()), 6), "maior parte": round(float(am["parte em alerta"].max()), 4),
                                "menor parte com limite fixo": round(float(af["parte em alerta"].min()), 6),
                                "maior parte com limite fixo": round(float(af["parte em alerta"].max()), 6),
                                "precisao": round(float(precisao), 6), "lift": round(float(precisao / media), 4),
                                "cobertura": round(float(am["atrasos em alerta"].sum() / am.atrasos.sum()), 6),
                                "custo maximo da acao": round(float(m.custo_maximo(precisao)), 6)},
            "premissas": m.PREMISSAS, "variaveis": m.VARIAVEIS, "categoricas": m.CATEGORICAS,
            "pedidos treino": int((d.entrega < m.FIM).sum()), "dados ate": str((m.FIM - pd.Timedelta(days=1)).date()),
            "teste": {k: round(float(v), 4) for k, v in r.items()}}
    joblib.dump(final, os.path.join(pasta_modelo, "modelo.joblib"))
    with open(os.path.join(pasta_modelo, "metadados.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    with mlflow.start_run(run_name="final"):
        mlflow.log_params({"modelo": escolhido, **CONFIGS[escolhido][1], "limite_alerta": limite})
        mlflow.log_artifact(os.path.join(pasta_modelo, "metadados.json"))

    graficos(pg, fg, fl, decis, imp, teste, mensal, escolhido, img)
    return {"validacao": val, "teste": teste, "faixas": faixas, "decis": decis, "importancia": imp,
            "escolhido": escolhido, "alerta": alerta, "meta": meta, "base": d}


def estilo(ax, titulo):
    ax.set_title(titulo, loc="left", fontsize=11, color=ESCURO, fontweight="bold")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=ESCURO, labelsize=9)


def salvar(fig, img, nome):
    fig.tight_layout(); fig.savefig(os.path.join(img, nome), dpi=130); plt.close(fig)


def graficos(pg, fg, fl, decis, imp, teste, mensal, escolhido, img):
    base = pg.y.mean()
    # 1. atraso real por decil de risco
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.bar(decis.index, decis.real * 100, color=[AZUL if i == 10 else CINZA for i in decis.index])
    ax.axhline(base * 100, color=LARANJA, ls="--", lw=1.2)
    ax.text(0.6, base * 100, f" média {br(base * 100)}%", va="bottom", color=LARANJA, fontsize=9)
    ax.set_xticks(decis.index); ax.set_xlabel("decil de risco previsto (10 = maior risco)"); ax.set_ylabel("% de pedidos atrasados")
    estilo(ax, f"Os 10% de maior risco atrasam {br(decis.real.iloc[-1] * 100)}%, "
               f"{br(decis.real.iloc[-1] / base)}x a média")
    salvar(fig, img, "01decis.png")

    # 2. custo máximo da ação por faixa de risco
    fig, ax = plt.subplots(figsize=(8, 4.8))
    x = fg.faixa * 100
    ax.plot(x, fg["custo maximo da acao"], color=AZUL, lw=2.2, marker="o", label=rotulo(escolhido))
    ax.plot(x, fl["custo maximo da acao"], color=CINZA, lw=2.2, marker="o", label="regressão logística")
    ax.axhline(m.custo_maximo(base), color=LARANJA, ls="--", lw=1.2, label="sem modelo (sorteio)")
    ax.set_xlabel("% de pedidos com ação (os de maior risco)"); ax.set_ylabel("custo máximo da ação por pedido (R$)")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=9)
    c10 = fg.set_index("faixa").loc[0.10, "custo maximo da acao"]
    estilo(ax, f"Nos 10% de maior risco, a ação se paga se custar até R$ {br(c10, 2)} por pedido")
    salvar(fig, img, "02custoacao.png")

    # 3. importância SHAP
    top = imp.head(12)[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.barh([NOMES.get(i, i) for i in top.index], top.values, color=[AZUL if i == top.index[-1] else CINZA for i in top.index])
    ax.set_xlabel("média do |SHAP| (log-odds)")
    estilo(ax, f"{NOMES.get(imp.index[0], imp.index[0]).capitalize()} é o que mais pesa no risco")
    salvar(fig, img, "03shap.png")

    # 4. lift por mês do teste
    fig, ax = plt.subplots(figsize=(8, 4.8))
    t = teste.pivot(index="origem", columns="modelo", values="lift top 10")
    x = np.arange(len(t))
    ax.bar(x - 0.2, t["logistica"], width=0.4, color=CINZA, label="regressão logística")
    ax.bar(x + 0.2, t[escolhido], width=0.4, color=AZUL, label=rotulo(escolhido))
    ax.axhline(1, color=LARANJA, ls="--", lw=1.2)
    ax.set_xticks(x); ax.set_xticklabels(t.index); ax.set_ylabel("lift nos 10% de maior risco")
    ax.legend(frameon=False, fontsize=9)
    estilo(ax, f"O modelo supera o sorteio em todos os {len(t)} meses de teste "
               f"(lift médio {br(t[escolhido].mean())}x)" if (t[escolhido] > 1).all()
           else f"Lift médio de {br(t[escolhido].mean())}x nos meses de teste")
    salvar(fig, img, "04backtest.png")

    # 5. taxa mensal
    fig, ax = plt.subplots(figsize=(8, 4.8))
    cor = []
    for mes in mensal.mes:
        dt = pd.Timestamp(f"{mes[3:]}-{mes[:2]}-01")
        cor.append(AZUL if str(dt.date()) in m.ORIGENS_TESTE else LARANJA if str(dt.date()) in m.ORIGENS_VALIDACAO else CINZA)
    ax.bar(range(len(mensal)), mensal.taxa * 100, color=cor)
    ax.set_xticks(range(len(mensal))); ax.set_xticklabels(mensal.mes, rotation=90, fontsize=8)
    ax.set_ylabel("% de pedidos atrasados")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=r) for c, r in ((CINZA, "só treino"), (LARANJA, "validação"), (AZUL, "teste"))],
              frameon=False, fontsize=9)
    pico = mensal.loc[mensal.taxa.idxmax()]
    estilo(ax, f"O atraso muda muito de um mês para outro: pico de {br(pico.taxa * 100)}% em {pico.mes}")
    salvar(fig, img, "05taxamensal.png")


if __name__ == "__main__":
    r = principal()
    pd.set_option("display.width", 220); pd.set_option("display.max_columns", 20)
    print(r["validacao"][["modelo", "pr auc", "roc auc", "lift top 10"]].round(3))
    print(r["teste"][["modelo", "origem", "taxa real", "pr auc", "roc auc", "lift top 10"]].round(3))
    print(r["faixas"].round(3))
