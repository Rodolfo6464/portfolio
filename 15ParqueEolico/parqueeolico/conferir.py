"""Refaz o modelo em Python, sem ler nenhuma fórmula da planilha. Serve de segundo caminho para os testes."""
import csv
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
BASE = dict(potencia=60, preco=270, capex=5600, om=110, tust=90, divida=0.6, juros=0.08, prazo=16, meta=0.12)


def usinas():
    linhas = [r for r in csv.DictReader(open(AQUI / "dados" / "usinas2026.csv", encoding="utf-8"), delimiter=";") if int(r["dias"]) >= 300]
    p, g, c, d = (np.array([float(r[k]) for r in linhas]) for k in ("potencia", "gerado", "cortado", "dias"))
    g, c, p = g.round(1), c.round(1), p.round(1)
    return (g + c) * 1000 / (p * 24 * d), c / (g + c), c.sum() / (g.sum() + c.sum())


def cenarios():
    _, corte, media = usinas()
    return [0.0, np.percentile(corte, 10), media, np.median(corte), np.percentile(corte, 90)]


def fluxo(corte, preco=None, anos=20, **mudar):
    """Fluxo do acionista: dois anos de obra e vinte de operação, em R$ milhões."""
    b = {**BASE, **mudar}
    preco = preco or b["preco"]
    fator = np.median(usinas()[0])
    obra = b["potencia"] * b["capex"] / 1000
    saldo, saida = 0.0, []
    for _ in range(2):
        saida.append(-obra / 2 * (1 - b["divida"]) - saldo * b["juros"])
        saldo += obra / 2 * b["divida"]
    parcela = saldo * b["juros"] / (1 - (1 + b["juros"]) ** -b["prazo"])
    for ano in range(1, 21):
        receita = b["potencia"] * 8.76 * fator * (1 - (corte if ano <= anos else 0)) * preco / 1000
        imposto = 0.0365 * receita + 0.15 * 0.08 * receita + 0.10 * max(0, 0.08 * receita - 0.24) + 0.09 * 0.12 * receita
        caixa = receita - imposto - b["potencia"] * (b["om"] + b["tust"]) / 1000
        saida.append(caixa - (parcela if ano <= b["prazo"] else 0))
    return np.array(saida)


def retorno(f):
    """Taxa interna por bisseção; None quando o acionista não recupera o que pôs."""
    if f.sum() <= 0:
        return None
    vp = lambda t: (f / (1 + t) ** np.arange(len(f))).sum()
    a, b = 0.0, 1.0
    for _ in range(200):
        m = (a + b) / 2
        a, b = (m, b) if vp(m) > 0 else (a, m)
    return a


def corte_maximo(meta=0.12):
    a, b = -1.0, 1.0
    vp = lambda c: (fluxo(c) / (1 + meta) ** np.arange(1, 23)).sum()
    for _ in range(200):
        m = (a + b) / 2
        a, b = (m, b) if vp(m) > 0 else (a, m)
    return a


if __name__ == "__main__":
    for c in cenarios():
        print(f"{c:.4f}", retorno(fluxo(c)))
    print("corte máximo", corte_maximo())
