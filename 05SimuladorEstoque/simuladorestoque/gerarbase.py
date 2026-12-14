"""Gera a base sintética da Quarzela Distribuidora (fictícia). Semente fixa."""
import numpy as np, pandas as pd, os, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else "dados"
os.makedirs(f"{OUT}/brutos", exist_ok=True)
rng = np.random.default_rng(42)

meses = pd.period_range("2024-11", "2026-10", freq="M")
data_ref = pd.Timestamp("2026-10-31")
saz = {1: .85, 2: .9, 3: 1.0, 4: 1.0, 5: 1.35, 6: 1.0, 7: .95, 8: 1.0, 9: 1.0, 10: 1.05, 11: 1.15, 12: 1.55}

cats = {"Cabelos": (12, 24), "Maquiagem": (18, 24), "Perfumaria": (45, 36), "Skincare": (30, 18),
        "Corpo e Banho": (10, 24), "Unhas": (6, 30), "Higiene": (5, 24), "Infantil": (9, 18)}
forn = pd.DataFrame({"cod_fornecedor": [f"F{i:02d}" for i in range(1, 13)],
                     "fornecedor": [f"Fornecedor {c}" for c in "ABCDEFGHIJKL"],
                     "prazo_reposicao_dias": rng.choice([7, 10, 14, 21, 30, 45, 60], 12)})

n = 300
cat = rng.choice(list(cats), n)
prod = pd.DataFrame({
    "cod_produto": [f"P{i:04d}" for i in range(1, n + 1)],
    "produto": [f"{c} item {i:03d}" for i, c in zip(range(1, n + 1), cat)],
    "categoria": cat,
    "cod_fornecedor": rng.choice(forn.cod_fornecedor, n),
})
prod["custo"] = np.round([cats[c][0] * rng.lognormal(0, .35) for c in cat], 2)
prod["preco"] = np.round(prod.custo * rng.uniform(1.6, 2.4, n), 2)
prod["validade_meses"] = [cats[c][1] for c in cat]

lento = rng.random(n) < .2
base = np.where(lento, rng.uniform(1, 6, n), rng.lognormal(3.2, .8, n))
ruido = np.where(lento, 1.0, rng.uniform(.15, .6, n))
vendas = np.zeros((n, 24), int)
for j, m in enumerate(meses):
    tend = 1 + .01 * j
    lam = base * saz[m.month] * tend * rng.lognormal(0, ruido)
    vendas[:, j] = rng.poisson(lam)

lt = prod.cod_fornecedor.map(forn.set_index("cod_fornecedor").prazo_reposicao_dias).values
alvo_dias = np.where(lento, rng.uniform(120, 400, n), rng.uniform(25, 140, n))
saldo0 = np.round(base * rng.uniform(1, 4, n)).astype(int)
compras = np.zeros((n, 24), int)
saldo = saldo0.copy().astype(float)
for j in range(24):
    d = vendas[:, max(0, j - 3):j + 1].mean(1) / 30
    alvo = d * alvo_dias
    pp = d * lt * 1.2
    q = np.where(saldo - vendas[:, j] < pp, np.maximum(0, alvo - (saldo - vendas[:, j])), 0)
    q = np.round(q * rng.uniform(.9, 1.3, n)).astype(int)
    compras[:, j] = q
    vendas[:, j] = np.minimum(vendas[:, j], (saldo + q).astype(int))
    saldo = saldo + q - vendas[:, j]
saldo_final = saldo.astype(int)
dias_val = rng.integers(30, 720, n)
perto = rng.random(n) < .12
dias_val[perto] = rng.integers(10, 120, perto.sum())
validade = data_ref + pd.to_timedelta(dias_val, "D")

# ---------------- brutos (com problemas plantados) ----------------
linhas = []
for i, c in enumerate(prod.cod_produto):
    for j, m in enumerate(meses):
        if vendas[i, j] > 0:
            linhas.append([m.to_timestamp().strftime("%Y-%m-") + f"{rng.integers(1, 28):02d}", c, int(vendas[i, j])])
vb = pd.DataFrame(linhas, columns=["data", "cod_produto", "quantidade"])
log = []
idx_d = rng.choice(len(vb), 12, replace=False)
def data_ruim(d, k):
    y, m = d[:4], d[5:7]
    return [f"{y}-{m}-32", f"{y}-{m}-00", f"32/{m}/{y}", f"{y}-{m}-45"][k % 4]
vb.loc[idx_d, "data"] = [data_ruim(d, k) for k, d in enumerate(vb.loc[idx_d, "data"])]
log.append(("Vendas", "Data inválida", 12, "Dia 01 do mês informado"))
livres = np.setdiff1d(np.arange(len(vb)), idx_d)
idx = rng.choice(livres, 40, replace=False)
vb = pd.concat([vb, vb.iloc[idx]], ignore_index=True); log.append(("Vendas", "Linha duplicada", 40, "Removida"))
idx = rng.choice(len(vb), 30, replace=False)
def suja(c, k):
    num = int(c[1:])
    return [f" {c.lower()}", f"P{num}", f"p-{num:04d}"][k % 3]
vb.loc[idx, "cod_produto"] = [suja(c, k) for k, c in enumerate(vb.loc[idx, "cod_produto"])]
log.append(("Vendas", "Código fora do padrão", 30, "Padronizado Pnnnn"))
vb = vb.sample(frac=1, random_state=7).reset_index(drop=True)

cb = pd.DataFrame([[m.strftime("%Y-%m"), c, int(compras[i, j])] for i, c in enumerate(prod.cod_produto)
                   for j, m in enumerate(meses) if compras[i, j] > 0], columns=["mes", "cod_produto", "quantidade"])
eb = pd.DataFrame({"cod_produto": prod.cod_produto, "saldo_inicial": saldo0, "saldo_atual": saldo_final,
                   "data_validade_lote": validade.strftime("%Y-%m-%d")})
neg = rng.choice(n, 6, replace=False)
eb.loc[neg, "saldo_atual"] = -rng.integers(1, 15, 6)
log.append(("Estoque", "Saldo negativo", 6, "Recalculado pelo saldo inicial, compras e vendas"))

sem_sub = lambda d: d.rename(columns=lambda c: c.replace("_", ""))   # cabeçalhos sem "_"
sem_sub(vb).to_csv(f"{OUT}/brutos/vendas.csv", index=False, sep=";")
sem_sub(cb).to_csv(f"{OUT}/brutos/compras.csv", index=False, sep=";")
sem_sub(eb).to_csv(f"{OUT}/brutos/estoque.csv", index=False, sep=";")
sem_sub(prod).to_csv(f"{OUT}/brutos/produtos.csv", index=False, sep=";")
sem_sub(forn).to_csv(f"{OUT}/brutos/fornecedores.csv", index=False, sep=";")

# ---------------- limpeza ----------------
v = pd.read_csv(f"{OUT}/brutos/vendas.csv", sep=";", dtype=str).rename(columns={"codproduto": "cod_produto"})
n_bruto = len(v)
v["cod_produto"] = v.cod_produto.str.strip().str.upper().str.replace("-", "", regex=False)
v["cod_produto"] = "P" + v.cod_produto.str[1:].astype(int).map("{:04d}".format)
dup = v.duplicated(["data", "cod_produto", "quantidade"], keep="first")
v = v[~dup].copy()
dt = pd.to_datetime(v.data, format="%Y-%m-%d", errors="coerce")
inval = dt.isna()
mes_txt = np.where(v.data.str.contains("/"), v.data.str[-4:] + "-" + v.data.str[3:5], v.data.str[:7])
v.loc[inval, "data"] = pd.Series(mes_txt, index=v.index)[inval] + "-01"
v["mes"] = v.data.str[:7]

v["quantidade"] = v.quantidade.astype(int)
vm = v.pivot_table(index="cod_produto", columns="mes", values="quantidade", aggfunc="sum").reindex(prod.cod_produto).reindex(columns=[m.strftime("%Y-%m") for m in meses]).fillna(0).astype(int)
cm = cb.pivot_table(index="cod_produto", columns="mes", values="quantidade", aggfunc="sum").reindex(prod.cod_produto).reindex(columns=[m.strftime("%Y-%m") for m in meses]).fillna(0).astype(int)
e = eb.copy()
calc = e.saldo_inicial.values + cm.sum(axis=1).values - vm.sum(axis=1).values
e["saldo_atual"] = np.where(e.saldo_atual < 0, calc, e.saldo_atual)

ok_v = (vm.values == vendas).all()
ok_s = (e.saldo_atual.values == saldo_final).all()
pd.DataFrame(log, columns=["tabela", "problema", "linhas", "tratamento"]).to_csv(f"{OUT}/logqualidade.csv", index=False, sep=";")
prod.to_pickle(f"{OUT}/prod.pkl"); forn.to_pickle(f"{OUT}/forn.pkl"); vm.to_pickle(f"{OUT}/vm.pkl"); cm.to_pickle(f"{OUT}/cm.pkl"); e.to_pickle(f"{OUT}/est.pkl")
print("linhas vendas brutas", n_bruto, "limpas", len(v), "| vendas == geradas:", ok_v, "| saldos == gerados:", ok_s,
      "| duplicadas removidas", int(dup.sum()), "| datas inválidas", int(inval.sum()))
