"""Treina e avalia os modelos de nota baixa e de motivos, faz a análise das reclamações e salva modelos,
tabelas e gráficos. Uso: python treinar.py"""
import json, os
import joblib
import numpy as np
import pandas as pd
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import f1_score, precision_score, recall_score

import dados as D
import modelos as Mo
import motivos as Mt

torch.set_num_threads(1)  # resultados iguais a cada execução
AZUL, LARANJA, ESCURO, CINZA = "#2a78d6", "#eb6834", "#1f3a5f", "#b8c2cc"
NOMES_MODELO = {"logistica": "TF-IDF + regressão logística", "media": "média de embeddings", "gru": "BiGRU com atenção"}


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def normal(t):
    return " ".join(Mo.tokens(t))


def avaliar_motivos(y, p):
    linhas = []
    for j, m in enumerate(Mt.MOTIVOS):
        linhas.append({"motivo": m, "precisao": precision_score(y[:, j], p[:, j], zero_division=0),
                       "cobertura": recall_score(y[:, j], p[:, j], zero_division=0), "f1": f1_score(y[:, j], p[:, j], zero_division=0)})
    linhas.append({"motivo": "todos", "precisao": precision_score(y, p, average="micro", zero_division=0),
                   "cobertura": recall_score(y, p, average="micro", zero_division=0), "f1": f1_score(y, p, average="micro", zero_division=0)})
    return pd.DataFrame(linhas)


def principal(saida="saida", img="img", pasta_modelo="modelo"):
    for p in (saida, img, pasta_modelo):
        os.makedirs(p, exist_ok=True)
    d = D.montar()
    tr, va, te = (d[d.periodo == k] for k in ("treino", "validacao", "teste"))

    # 1. nota baixa (1 ou 2) a partir do texto
    vistos = set(tr.texto.map(normal))
    novo = ~te.texto.map(normal).isin(vistos).values
    modelos, linhas, prev = {}, [], {}
    modelos["logistica"] = Mo.Logistica().fit(tr.texto, tr.baixa)
    for tipo in ("media", "gru"):
        modelos[tipo] = Mo.Rede(tipo).fit(tr.texto.tolist(), tr.baixa.values, va.texto.tolist(), va.baixa.values)
    for nome, mod in modelos.items():
        pv = mod.prever(va.texto.tolist() if nome != "logistica" else va.texto)
        pt = mod.prever(te.texto.tolist() if nome != "logistica" else te.texto)
        lim = Mo.melhor_limite(va.baixa.values, pv)
        prev[nome] = pt
        mt = Mo.metricas(te.baixa.values, pt, lim)
        mn = Mo.metricas(te.baixa.values[novo], pt[novo], lim)
        linhas.append({"modelo": nome, "limite": lim, **{f"teste {k}": v for k, v in mt.items()},
                       **{f"texto novo {k}": v for k, v in mn.items()}})
    comp = pd.DataFrame(linhas).set_index("modelo")
    comp.to_csv(os.path.join(saida, "comparativo.csv"))
    hist = pd.concat([pd.DataFrame(modelos[t].historico).assign(modelo=t) for t in ("media", "gru")])
    hist.to_csv(os.path.join(saida, "historico.csv"), index=False)
    # concordância entre os modelos: onde a BiGRU e a logística discordam
    dif = pd.DataFrame({"logistica": prev["logistica"], "gru": prev["gru"]})
    dif["discordam"] = (dif.logistica >= comp.loc["logistica", "limite"]) != (dif.gru >= comp.loc["gru", "limite"])

    # 2. motivos: rótulos das regras nas reclamações de treino, modelo aprendido, comparação com 300 rótulos à mão
    rec = d[d.baixa == 1].copy()
    regras = np.array([[int(m in s) for m in Mt.MOTIVOS] for s in rec.texto.map(Mt.rotular)])
    rec[[f"regra {m}" for m in Mt.MOTIVOS]] = regras
    rtr = rec[rec.periodo == "treino"]
    mot = Mo.Motivos().fit(rtr.texto, {m: rtr[f"regra {m}"].values for m in Mt.MOTIVOS}, Mt.MOTIVOS)
    rec[[f"modelo {m}" for m in Mt.MOTIVOS]] = (mot.prever(rec.texto) >= 0.5).astype(int)
    gold = pd.read_csv(os.path.join("dados", "rotulosmanuais.csv"))
    g = gold.merge(rec, on=["avaliacao", "pedido", "trecho"], how="left", validate="one_to_one")
    assert g.texto.notna().all(), "rótulos manuais sem texto correspondente"
    g["grupo"] = np.where(np.random.default_rng(7).random(len(g)) < 1 / 3, "escolha", "teste")
    Y = g[Mt.MOTIVOS].values
    metodos = {"regras": g[[f"regra {m}" for m in Mt.MOTIVOS]].values,
               "modelo": g[[f"modelo {m}" for m in Mt.MOTIVOS]].values}
    metodos["regras ou modelo"] = np.maximum(metodos["regras"], metodos["modelo"])
    esc = g.grupo.values == "escolha"
    f1_esc = {k: f1_score(Y[esc], v[esc], average="micro") for k, v in metodos.items()}
    escolhido = max(f1_esc, key=f1_esc.get)  # escolhido em 100 rótulos; os outros 200 só medem
    av = pd.concat([avaliar_motivos(Y[~esc], v[~esc]).assign(metodo=k) for k, v in metodos.items()])
    av.to_csv(os.path.join(saida, "motivosavaliacao.csv"), index=False)

    col = {"regras": "regra", "modelo": "modelo"}
    if escolhido == "regras ou modelo":
        for m in Mt.MOTIVOS:
            rec[m] = np.maximum(rec[f"regra {m}"], rec[f"modelo {m}"])
    else:
        for m in Mt.MOTIVOS:
            rec[m] = rec[f"{col[escolhido]} {m}"]
    rec["outro"] = (rec[Mt.MOTIVOS].sum(axis=1) == 0).astype(int)
    todos = Mt.MOTIVOS + ["outro"]
    parte = rec[todos].mean().rename("parte das reclamacoes")
    cruz = pd.DataFrame({m: {"pedidos atrasados": rec.loc[rec[m] == 1, "atrasou"].mean(),
                             "pedidos nao entregues": 1 - rec.loc[rec[m] == 1, "entregue"].mean(),
                             "nota media": rec.loc[rec[m] == 1, "nota"].mean(), "reclamacoes": int(rec[m].sum())} for m in todos}).T
    pd.concat([parte, cruz], axis=1).to_csv(os.path.join(saida, "motivos.csv"))
    tri = rec.assign(tri=rec.data.dt.to_period("Q").astype(str)).groupby("tri")[todos].mean()
    tri = tri[rec.groupby(rec.data.dt.to_period("Q").astype(str)).size() >= 200]
    tri.to_csv(os.path.join(saida, "motivostrimestre.csv"))
    base_atraso = d.atrasou.mean()

    resumo = {"comentarios": int(len(d)), "reclamacoes": int(len(rec)), "treino": int(len(tr)), "validacao": int(len(va)),
              "teste": int(len(te)), "texto novo no teste": float(novo.mean()), "motivo escolhido": escolhido,
              "f1 escolha": f1_esc, "atraso geral": float(base_atraso),
              **{f"{n} {k}": float(comp.loc[n, f"teste {k}"]) for n in comp.index for k in ["roc auc", "pr auc", "f1"]},
              **{f"{n} texto novo roc auc": float(comp.loc[n, "texto novo roc auc"]) for n in comp.index},
              "discordancia gru logistica": float(dif.discordam.mean())}
    with open(os.path.join(saida, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=2)
    torch.save({"estado": modelos["gru"].net.state_dict(), "vocab": modelos["gru"].vocab.palavras,
                "limite": float(comp.loc["gru", "limite"])}, os.path.join(pasta_modelo, "gru.pt"))
    joblib.dump({"motivos": mot, "logistica": modelos["logistica"]}, os.path.join(pasta_modelo, "modelos.joblib"))

    graficos(comp, av, escolhido, parte, cruz, tri, base_atraso, img)
    return {"base": d, "modelos": modelos, "comparativo": comp, "motivos": mot, "avaliacao motivos": av,
            "reclamacoes": rec, "resumo": resumo, "rotulos": g, "cruzamento": cruz, "parte": parte}


def estilo(ax, titulo):
    ax.set_title(titulo, loc="left", fontsize=11, color=ESCURO, fontweight="bold")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=ESCURO, labelsize=9)


def salvar(fig, img, nome):
    fig.tight_layout(); fig.savefig(os.path.join(img, nome), dpi=130); plt.close(fig)


def graficos(comp, av, escolhido, parte, cruz, tri, base_atraso, img):
    fig, ax = plt.subplots(figsize=(8, 4.8))
    x = np.arange(len(comp))
    ax.bar(x - 0.2, comp["teste pr auc"], 0.4, color=[AZUL if m == "gru" else CINZA for m in comp.index], label="PR AUC")
    ax.bar(x + 0.2, comp["teste f1"], 0.4, color=[ESCURO if m == "gru" else "#dde3ea" for m in comp.index], label="F1")
    for i, m in enumerate(comp.index):
        ax.text(i - 0.2, comp.loc[m, "teste pr auc"] + 0.01, br(comp.loc[m, "teste pr auc"], 3), ha="center", fontsize=8, color=ESCURO)
        ax.text(i + 0.2, comp.loc[m, "teste f1"] + 0.01, br(comp.loc[m, "teste f1"], 3), ha="center", fontsize=8, color=ESCURO)
    ax.set_xticks(x); ax.set_xticklabels([NOMES_MODELO[m] for m in comp.index]); ax.set_ylim(0.5, 1)
    ax.set_xlabel("barra da esquerda: PR AUC; da direita: F1 no limite escolhido na validação")
    g, l = comp.loc["gru"], comp.loc["logistica"]
    estilo(ax, f"A BiGRU supera a regressão logística por pouco: F1 de {br(g['teste f1'], 3)} contra {br(l['teste f1'], 3)}")
    salvar(fig, img, "02modelos.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    p = parte.sort_values()
    ax.barh([Mt.NOME[m] for m in p.index], p.values * 100, color=[AZUL if m == p.index[-1] else CINZA for m in p.index])
    for i, v in enumerate(p.values):
        ax.text(v * 100 + 0.5, i, f"{br(v * 100, 0)}%", va="center", fontsize=9, color=ESCURO)
    ax.set_xlabel("% das reclamações (uma pode ter mais de um motivo)")
    estilo(ax, f"{br(p.iloc[-1] * 100, 0)}% das reclamações falam de {Mt.NOME[p.index[-1]]}")
    salvar(fig, img, "01motivos.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    c = cruz.loc[Mt.MOTIVOS + ["outro"]]
    y = np.arange(len(c))
    ax.barh(y + 0.2, c["pedidos atrasados"] * 100, 0.4, color=AZUL, label="entregue com atraso (entre os entregues)")
    ax.barh(y - 0.2, c["pedidos nao entregues"] * 100, 0.4, color=LARANJA, label="não entregue (entre todos)")
    ax.axvline(base_atraso * 100, color=CINZA, ls="--", lw=1.2)
    ax.text(base_atraso * 100, len(c) - 0.4, f" atraso entre todos os pedidos entregues com comentário: {br(base_atraso * 100)}%", fontsize=8, color=ESCURO)
    ax.set_yticks(y); ax.set_yticklabels([Mt.NOME[m] for m in c.index]); ax.set_xlabel("% dos pedidos com esse motivo")
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.45, -0.13), ncol=2)
    e = c.loc["entrega"]
    estilo(ax, f"Nas queixas de entrega, {br(e['pedidos atrasados'] * 100, 0)}% atrasaram e {br(e['pedidos nao entregues'] * 100, 0)}% nem foram entregues")
    salvar(fig, img, "03atraso.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    t = av[av.motivo != "todos"].pivot(index="motivo", columns="metodo", values="f1").loc[Mt.MOTIVOS]
    x = np.arange(len(t))
    cores = {"regras": CINZA, "modelo": LARANJA, "regras ou modelo": AZUL}
    for k, (met, cor) in enumerate(cores.items()):
        ax.bar(x + (k - 1) * 0.27, t[met], 0.27, color=cor, label=met)
    ax.set_xticks(x); ax.set_xticklabels([Mt.NOME[m].split(" ou ")[0].split(",")[0] for m in t.index], fontsize=8)
    ax.set_ylim(0, 1); ax.set_ylabel("F1 nos 200 rótulos de teste"); ax.legend(frameon=False, fontsize=9, ncol=3)
    tot = av[av.motivo == "todos"].set_index("metodo").f1
    estilo(ax, f"Com {escolhido}, o F1 nos rótulos à mão é {br(tot[escolhido], 2)} (regras sozinhas: {br(tot['regras'], 2)})")
    salvar(fig, img, "04avaliacaomotivos.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    cor = {"entrega": AZUL, "incompleto": "#6aa5e8", "errado": LARANJA, "defeito": ESCURO, "atendimento": CINZA}
    for m in Mt.MOTIVOS:
        ax.plot(tri.index, tri[m] * 100, marker="o", color=cor[m], lw=2, label=Mt.NOME[m])
    ax.set_ylabel("% das reclamações do trimestre"); ax.legend(frameon=False, fontsize=8, ncol=2)
    ax.tick_params(axis="x", rotation=45)
    pico = tri.entrega.idxmax()
    estilo(ax, f"Queixas de entrega chegam a {br(tri.entrega.max() * 100, 0)}% das reclamações em {pico}")
    salvar(fig, img, "05trimestres.png")


if __name__ == "__main__":
    r = principal()
    pd.set_option("display.width", 200)
    print(r["comparativo"].round(3).T)
    print(r["avaliacao motivos"].round(3))
    print(pd.read_csv("saida/motivos.csv").round(3))
    print(json.dumps(r["resumo"], ensure_ascii=False, indent=1))
