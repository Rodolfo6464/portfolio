"""Gera as imagens da vitrine a partir de saida/*.csv."""
import pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})
fmt = lambda s: s.replace(",", "X").replace(".", ",").replace("X", ".")

r = pd.read_csv("saida/resumoregra.csv").rename(columns={"descrição": "descricao", "valor em risco": "vlr_em_risco", "pct do gasto": "pct_do_gasto"}).sort_values("vlr_em_risco")
lab = [f"{a}  {b}" for a, b in zip(r.regra, r.descricao)]
fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=200)
top2 = r.vlr_em_risco.nlargest(2).values
b = ax.barh(lab, r.vlr_em_risco / 1e6, color=["#2a78d6" if v in top2 else "#b8c2cc" for v in r.vlr_em_risco])
for bar, v, n, p in zip(b, r.vlr_em_risco, r.despesas, r.pct_do_gasto):
    ax.text(bar.get_width() + 2, bar.get_y() + bar.get_height() / 2,
            fmt(f"R$ {v/1e6:,.1f} mi | {n:,} despesas | {p:.1f}% do gasto"), va="center", fontsize=10, color="#333")
ax.set_xlabel("Valor em risco (R$ milhões)"); ax.set_xlim(0, r.vlr_em_risco.max() / 1e6 * 1.75)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
fig.suptitle("Concentração em fornecedor responde pela maior parte do valor em risco; duplicatas são raras",
             x=0.01, ha="left", fontsize=15, fontweight="bold")
fig.text(0.01, 0.01, "Cota Parlamentar 2023-2025 (Câmara dos Deputados). Indícios para revisão, não irregularidades. "
         "Uma despesa pode cair em mais de uma regra.", fontsize=9, color="#666")
plt.tight_layout(rect=(0, 0.03, 1, 0.95)); plt.savefig("img/01valoremriscoporregra.png"); plt.close()

c = pd.read_csv("saida/contagemcamadas.csv").set_index("camada").linhas
etapas = [("Arquivos\noficiais", c["bruto"], "linhas"), ("Bruto", c["bruto"], "linhas"), ("Tratado", c["tratado"], "linhas"),
          ("Modelo\nfato + 4 dim.", c["modelo (fato)"], "linhas"), ("9 regras", c["regras (ocorrências)"], "ocorrências"),
          ("Fila de\nrevisão", c["fila de revisão"], "despesas")]
fig, ax = plt.subplots(figsize=(12.8, 3.2), dpi=200); ax.axis("off"); w = 1 / len(etapas)
for i, (t, n, u) in enumerate(etapas):
    x = i * w + 0.01; last = i == len(etapas) - 1; col = "white" if last else "#1f3a5f"
    ax.add_patch(plt.Rectangle((x, 0.1), w - 0.04, 0.75, color="#2a78d6" if last else "#e8edf3", transform=ax.transAxes))
    ax.text(x + (w - 0.04) / 2, 0.62, t, ha="center", va="center", fontsize=11, color=col, transform=ax.transAxes, fontweight="bold")
    ax.text(x + (w - 0.04) / 2, 0.28, fmt(f"{n:,}") + f"\n{u}", ha="center", va="center", fontsize=10, color=col, transform=ax.transAxes)
    if not last:
        ax.annotate("", xy=(x + w + 0.005, 0.475), xytext=(x + w - 0.035, 0.475), xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->", color="#666"))
ax.set_title("Caminho dos dados: nenhuma linha perdida até o modelo", loc="left", fontsize=14, fontweight="bold")
plt.savefig("img/02caminhodosdados.png", bbox_inches="tight"); plt.close()
print("ok")
