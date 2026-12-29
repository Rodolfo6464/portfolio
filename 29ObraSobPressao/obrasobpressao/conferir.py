"""Refaz a obra em Python puro, sem ler as fórmulas, e roda a mesma obra em todos os estados e meses de começo."""
import csv
from pathlib import Path
from statistics import median

from base import ETAPAS, FIM_DADO, PADRAO, custos, meses

AQUI = Path(__file__).parent


def andamento(prazo, col):
    """Parte feita em cada mês: cada etapa anda em linha reta entre o começo e o fim dela."""
    def ate(fr):
        return sum(e[col] * min(1, max(0, (fr - e[3]) / (e[4] - e[3]))) for e in ETAPAS)
    return [ate((k + 1) / prazo) - ate(k / prazo) for k in range(prazo)]


def obra(D, uf, inicio, area, prazo, atraso, canteiro, projecao, **_):
    n = prazo + atraso
    preco = dict(D[uf])
    for m in meses(FIM_DADO, 40)[1:]:
        ant = meses(m, 1)[0] - 1 if m % 100 > 1 else (m // 100 - 1) * 100 + 12
        preco[m] = tuple(x * (1 + projecao) ** (1 / 12) for x in preco[ant])
    p = [preco[m] for m in meses(inicio, n)]
    mat0, mao0 = p[0]
    adm = canteiro * (mat0 + mao0)

    def total(t):
        a, b = andamento(t, 1), andamento(t, 2)
        return [area * sum(a[k] * p[k][0] for k in range(t)), area * sum(b[k] * p[k][1] for k in range(t)), area * sum(adm / prazo * p[k][1] / mao0 for k in range(t))]
    sem, com = total(prazo), total(n)
    orc = area * (mat0 + mao0 + adm)
    return {"orcado": orc, "material": sem[0] - area * mat0, "mao": sem[1] + sem[2] - area * (mao0 + adm), "atraso": sum(com) - sum(sem), "final": sum(com), "estouro": sum(com) / orc - 1}


def historico(D, prazo=18, atraso=0):
    ini = [m for m in sorted(D["RN"]) if meses(m, prazo + atraso)[-1] <= FIM_DADO]
    return [{"uf": u, "inicio": m, **obra(D, u, m, 1000, prazo, atraso, PADRAO["canteiro"], 0)} for u in sorted(D) for m in ini]


def tabelas():
    D = custos()
    sem, com = historico(D), historico(D, atraso=4)
    mes = sorted({r["inicio"] for r in sem})
    porm = [{"inicio": m, "rn": next(100 * r["estouro"] for r in sem if r["uf"] == "RN" and r["inicio"] == m), "meio": 100 * median(r["estouro"] for r in sem if r["inicio"] == m), "maior": 100 * max(r["estouro"] for r in sem if r["inicio"] == m), "menor": 100 * min(r["estouro"] for r in sem if r["inicio"] == m)} for m in mes]
    res = [{"reserva": k, "no prazo": 100 * sum(r["estouro"] <= k / 100 for r in sem) / len(sem), "atraso de 4 meses": 100 * sum(r["estouro"] <= k / 100 for r in com) / len(com)} for k in range(0, 26)]
    ano = [{"ano": a, "obras": len(x), "meio": 100 * median(r["estouro"] for r in x), "material": 100 * median(r["material"] / r["orcado"] for r in x), "mao": 100 * median(r["mao"] / r["orcado"] for r in x)} for a in range(2017, 2026) for x in [[r for r in sem if r["inicio"] // 100 == a]] if x]
    est = sorted(({"uf": u, **obra(D, u, **{k: v for k, v in PADRAO.items() if k != "uf"})} for u in D), key=lambda r: -r["estouro"])
    atr = [{"meses": k, **obra(D, **{**PADRAO, "atraso": k})} for k in range(0, 13)]
    return {"pormes": porm, "reserva": res, "ano": ano, "estados": est, "atraso": atr}


if __name__ == "__main__":
    for nome, t in tabelas().items():
        with open(AQUI / "saida" / f"{nome}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(t[0])
            w.writerows([f"{v:.4f}" if isinstance(v, float) else v for v in r.values()] for r in t)
        print(nome, *t[:30], sep="\n") if nome != "pormes" else None
