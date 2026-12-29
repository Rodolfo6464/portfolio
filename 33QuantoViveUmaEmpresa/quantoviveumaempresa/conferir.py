"""Refaz as curvas à mão, sem pacote de sobrevivência, e compara com as do R."""
import pandas as pd, numpy as np

FIM = pd.Timestamp("2026-11-30")

def km(meses, fechou, em):
    # a cada dia com fechamento, multiplica pela parte que sobreviveu entre as que ainda estavam abertas
    o = np.argsort(meses); m, f = np.asarray(meses)[o], np.asarray(fechou)[o]
    t, ini = np.unique(m, return_index=True)
    mortes = np.add.reduceat(f.astype(int), ini); risco = len(m) - ini
    s = np.cumprod(1 - mortes / risco)
    return [100 * s[np.searchsorted(t, e + 1e-9, side="right") - 1] for e in em]

def base():
    d = pd.read_csv("dados/empresas.csv.gz", sep=";", dtype={"situacao": str, "porte": str, "natureza": str}, parse_dates=["abertura", "data da situacao"])
    d = d[d.natureza.str.startswith("2") & (d.abertura <= FIM)].copy()
    d["tipo"] = np.where(d.mei == 1, "MEI", d.porte.map({"01": "Microempresa", "03": "Pequeno porte"}).fillna("Demais"))
    return d

def tempos(d, regra):
    f = (d.situacao.eq("08") | (regra == "ampla") & d.situacao.eq("04")) & (d["data da situacao"] <= FIM)
    m = (d["data da situacao"].where(f, FIM) - d.abertura).dt.days / 30.4375
    return m[m > 0], f[m > 0]

def comparar():
    d, r = base(), pd.read_csv("saida/curva.csv", sep=";"); pior = 0; n = 0
    for (tipo, regra), g in r.groupby(["grupo", "regra"]):
        g = g[g.mes > 0]; v = km(*tempos(d[d.tipo == tipo], regra), g.mes)
        pior = max(pior, np.abs(np.array(v) - g.viva).max()); n += len(g)
    return n, pior

if __name__ == "__main__":
    n, pior = comparar(); print(f"{n} pontos comparados, maior diferença {pior:.6f} ponto")
