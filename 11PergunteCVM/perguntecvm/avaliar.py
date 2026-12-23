"""Monta o corpus, treina intenção e ranker com perguntas de empresas de treino e avalia em outras empresas,
com outras formas de perguntar. Salva modelos, tabelas e gráficos. Uso: python avaliar.py"""
import json, os
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import corpus as C
import busca as B
import perguntas as P

AZUL, LARANJA, ESCURO, CINZA = "#2a78d6", "#eb6834", "#1f3a5f", "#b8c2cc"
MODOS = {"bm25": "BM25", "lsa": "LSA", "hibrido": "BM25 + LSA", "regras": "regras fixas", "ranker": "ranker aprendido"}
EXEMPLOS = [
    "Quem auditou a Natura em 2024?",
    "Quais os principais assuntos de auditoria da Petrobras em 2025?",
    "A Americanas tem incerteza sobre continuidade operacional em 2023?",
    "Como foi a opinião do auditor sobre a Oi em 2022?",
    "O auditor destacou alguma ênfase na Light em 2024?",
    "Quem auditou a Vale em 2023?",
]


def br(x, c=1):
    return f"{x:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def avaliar_modo(bus, gold, modo):
    linhas = []
    for g in gold.itertuples():
        idx, _, p = bus.ordenar(g.pergunta, modo=modo, k=10)
        rel = set(bus.relevantes(g.cnpj, g.ano, g.intencao))
        hits = [i in rel for i in idx]
        pos = next((k for k, h in enumerate(hits) if h), None)
        top = bus.t.iloc[idx[0]]
        linhas.append({"modo": modo, "intencao": g.intencao, "acerto 1": float(hits[0]), "recall 5": float(any(hits[:5])),
                       "mrr 10": 0.0 if pos is None else 1 / (pos + 1),
                       "documento certo": float(top.cnpj == g.cnpj and top.ano == g.ano),
                       "intencao prevista": B.INTENCOES[int(np.argmax(p))]})
    return pd.DataFrame(linhas)


def acerto_resposta(bus, gold):
    """Confere a resposta final com o rótulo do relatório certo (tipo de opinião vem da própria CVM)."""
    out = []
    for g in gold.itertuples():
        r = B.responder(bus, g.pergunta)
        certo = bus.rel[(bus.rel.cnpj == g.cnpj) & (bus.rel.ano == g.ano)].iloc[0]
        f = r["fonte"]
        if g.intencao == "auditor":
            ok = f["empresa"] == certo.empresa and f["ano"] == certo.ano and f["auditor"] == certo.auditor
        elif g.intencao == "opiniao":
            ok = f["empresa"] == certo.empresa and f["ano"] == certo.ano and certo.tipo.lower() in r["abertura"].lower()
        elif g.intencao == "continuidade":
            ok = f["empresa"] == certo.empresa and f["ano"] == certo.ano and r["abertura"].startswith("Sim" if certo.continuidade else "Não")
        else:
            rel = set(bus.relevantes(g.cnpj, g.ano, g.intencao))
            ok = r["trechos"][0]["id"] in rel
        out.append({"intencao": g.intencao, "resposta certa": float(ok)})
    return pd.DataFrame(out)


def principal(pasta_dados=None, saida="saida", img="img", pasta_modelo="modelo", n_treino=2500, n_aval=500):
    for p in (saida, img, pasta_modelo):
        os.makedirs(p, exist_ok=True)
    rel, tr = C.montar(pasta_dados)
    emp_treino, emp_teste = P.dividir_empresas(rel)
    treino = P.gerar(rel, emp_treino, P.TREINO, n_treino, 1, "treino")
    gold = P.gerar(rel, emp_teste, P.AVALIACAO, n_aval, 2, "avaliacao")
    treino.to_csv(os.path.join(saida, "perguntastreino.csv"), index=False)
    gold.to_csv(os.path.join(saida, "perguntasavaliacao.csv"), index=False)

    bus = B.Buscador().fit(tr, rel)
    intencao = B.Intencao().fit(treino.pergunta, treino.intencao)
    bus.treinar_ranker(treino.pergunta.tolist(), intencao, list(zip(treino.cnpj, treino.ano, treino.intencao)))

    res = pd.concat([avaliar_modo(bus, gold, m) for m in MODOS], ignore_index=True)
    res.to_csv(os.path.join(saida, "avaliacaodetalhe.csv"), index=False)
    tab = res.groupby("modo", sort=False)[["acerto 1", "recall 5", "mrr 10", "documento certo"]].mean().reindex(list(MODOS))
    tab.to_csv(os.path.join(saida, "comparativo.csv"))
    rk = res[res.modo == "ranker"]
    int_acc = float((rk.intencao == rk["intencao prevista"]).mean())
    resp = acerto_resposta(bus, gold)
    por_int = pd.concat([rk.groupby("intencao")[["acerto 1", "recall 5"]].mean(),
                         resp.groupby("intencao")["resposta certa"].mean()], axis=1).reindex(B.INTENCOES)
    por_int.to_csv(os.path.join(saida, "porintencao.csv"))
    coef = pd.Series(bus.ranker.coef_[0], index=B.VARIAVEIS, name="peso").sort_values(ascending=False)
    coef.round(6).to_csv(os.path.join(saida, "pesosranker.csv"))  # sem os últimos dígitos, que variam com o BLAS

    ex = []
    for q in EXEMPLOS:
        r = B.responder(bus, q)
        ex.append({"pergunta": q, "resposta": r["abertura"] + " " + " ".join(r["frases"]),
                   "fonte": f'{r["fonte"]["empresa"]}, {r["fonte"]["ano"]}, {r["trechos"][0]["secao"]}'})
    pd.DataFrame(ex).to_csv(os.path.join(saida, "exemplos.csv"), index=False)

    aud = rel.assign(grupo=rel.auditor.where(rel.auditor.isin(["PwC", "KPMG", "EY", "Deloitte"]), "outras"))
    cota = aud.groupby(["ano", "grupo"]).size().unstack(fill_value=0)
    cota = cota.div(cota.sum(axis=1), axis=0)
    cota.to_csv(os.path.join(saida, "auditores.csv"))
    cont = rel.groupby("ano").agg(relatorios=("cnpj", "size"), continuidade=("continuidade", "mean"))
    cont.to_csv(os.path.join(saida, "continuidade.csv"))

    resumo = {"relatorios": int(len(rel)), "empresas": int(rel.cnpj.nunique()), "trechos": int(len(tr)),
              "perguntas treino": int(len(treino)), "perguntas avaliacao": int(len(gold)),
              "empresas teste": len(emp_teste), "acuracia intencao": int_acc,
              "resposta certa": float(resp["resposta certa"].mean()),
              **{f"{m} {k}": float(tab.loc[m, k]) for m in MODOS for k in ["acerto 1", "recall 5", "mrr 10"]}}
    with open(os.path.join(saida, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=2)
    joblib.dump({"intencao": intencao, "ranker": bus.ranker, "lsa": bus.lsa}, os.path.join(pasta_modelo, "modelos.joblib"))

    graficos(tab, por_int, coef, cota, cont, resumo, img)
    return {"buscador": bus, "comparativo": tab, "porintencao": por_int, "resumo": resumo, "exemplos": pd.DataFrame(ex),
            "relatorios": rel, "trechos": tr, "treino": treino, "avaliacao": gold}


def estilo(ax, titulo):
    ax.set_title(titulo, loc="left", fontsize=11, color=ESCURO, fontweight="bold")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=ESCURO, labelsize=9)


def salvar(fig, img, nome):
    fig.tight_layout(); fig.savefig(os.path.join(img, nome), dpi=130); plt.close(fig)


def graficos(tab, por_int, coef, cota, cont, resumo, img):
    fig, ax = plt.subplots(figsize=(8, 4.8))
    x = np.arange(len(tab))
    ax.bar(x - 0.2, tab["acerto 1"] * 100, 0.4, color=[AZUL if m == "ranker" else CINZA for m in tab.index], label="certo em 1º lugar")
    ax.bar(x + 0.2, tab["recall 5"] * 100, 0.4, color=[ESCURO if m == "ranker" else "#dde3ea" for m in tab.index], label="certo entre os 5 primeiros")
    ax.set_xticks(x); ax.set_xticklabels([MODOS[m] for m in tab.index]); ax.set_ylabel("% das perguntas de avaliação")
    ax.set_xlabel("barra da esquerda: trecho certo em 1º lugar; da direita: entre os 5 primeiros")
    estilo(ax, f"O ranker acerta o trecho em 1º lugar em {br(tab.loc['ranker', 'acerto 1'] * 100, 0)}% das perguntas, "
               f"contra {br(tab.loc['bm25', 'acerto 1'] * 100, 0)}% do BM25")
    salvar(fig, img, "01comparativo.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    nomes = {"auditor": "auditor", "opiniao": "opinião", "paa": "assuntos de auditoria", "continuidade": "continuidade", "enfase": "ênfase"}
    v = por_int["resposta certa"] * 100
    ax.barh([nomes[i] for i in v.index][::-1], v.values[::-1], color=AZUL)
    for i, val in enumerate(v.values[::-1]):
        ax.text(val + 1, i, f"{br(val, 0)}%", va="center", fontsize=9, color=ESCURO)
    ax.set_xlim(0, 110); ax.set_xlabel("% de respostas certas")
    estilo(ax, f"{br(resumo['resposta certa'] * 100, 0)}% das respostas finais estão certas nas empresas de teste")
    salvar(fig, img, "02porintencao.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    nomesv = {"bm25": "BM25", "lsa": "LSA", "empresa": "empresa citada", "ano": "ano", "secao": "seção da intenção",
              "primeiro": "primeiro trecho", "empresa ano": "empresa x ano", "empresa secao": "empresa x seção",
              "empresa ano secao": "empresa x ano x seção"}
    c = coef[::-1]
    ax.barh([nomesv[i] for i in c.index], c.values, color=[AZUL if val > 0 else LARANJA for val in c.values])
    ax.axvline(0, color=CINZA, lw=1); ax.set_xlabel("peso no ranker (regressão logística)")
    estilo(ax, f"O ranker aprendeu a pesar mais {nomesv[coef.index[0]]}")
    salvar(fig, img, "03pesos.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    cores = {"PwC": AZUL, "KPMG": ESCURO, "EY": LARANJA, "Deloitte": "#6aa5e8", "outras": CINZA}
    base = np.zeros(len(cota))
    for g in ["PwC", "KPMG", "EY", "Deloitte", "outras"]:
        if g in cota:
            ax.bar(cota.index.astype(str), cota[g] * 100, bottom=base, color=cores[g], label=g)
            base += cota[g].values * 100
    ax.set_ylabel("% dos relatórios"); ax.legend(frameon=False, fontsize=9, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.08))
    big4 = (1 - cota["outras"].iloc[-1]) * 100
    estilo(ax, f"As quatro grandes assinam {br(big4, 0)}% dos relatórios de {cota.index[-1]}")
    salvar(fig, img, "04auditores.png")

    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.bar(cont.index.astype(str), cont.continuidade * 100, color=[AZUL if a == cont.index[-1] else CINZA for a in cont.index])
    for i, (a, r) in enumerate(cont.iterrows()):
        ax.text(i, r.continuidade * 100 + 0.2, f"{br(r.continuidade * 100)}%", ha="center", fontsize=9, color=ESCURO)
    ax.set_ylabel("% dos relatórios com incerteza de continuidade")
    estilo(ax, f"{br(cont.continuidade.iloc[-1] * 100)}% dos relatórios de {cont.index[-1]} apontam incerteza sobre a continuidade")
    salvar(fig, img, "05continuidade.png")


if __name__ == "__main__":
    r = principal()
    pd.set_option("display.width", 200)
    print(r["comparativo"].round(3)); print(r["porintencao"].round(3))
    print(json.dumps(r["resumo"], ensure_ascii=False, indent=1)); print(r["exemplos"].to_string())
