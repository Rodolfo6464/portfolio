"""Consolida o grupo em Python, direto dos lançamentos, sem ler as fórmulas da planilha."""
import csv
from collections import defaultdict
from pathlib import Path

AQUI = Path(__file__).parent
PARTE = {"ALI": 1.0, "LOG": 0.8, "VAR": 0.6, "USA": 1.0}
AJUSTES = [("ALI", "5.02", 380000), ("ALI", "2.02", -380000), ("ALI", "2.06", 129200), ("ALI", "7.01", -129200),
           ("VAR", "6.02", 6600), ("VAR", "2.04", -6600), ("VAR", "2.06", 2244), ("VAR", "7.01", -2244)]


def ler(nome):
    return list(csv.DictReader(open(AQUI / "dados" / f"{nome}.csv", encoding="utf-8"), delimiter=";"))


def consolidar(mes):
    cambio = {int(r["mes"]): (float(r["media"]), float(r["fechamento"])) for r in ler("cambio")}
    fim = cambio[mes][1]
    s = defaultdict(float)
    for r in ler("lancamentos"):
        e, m, c, v = r["empresa"], int(r["mes"]), r["conta"], float(r["valor"])
        if m > mes:
            continue
        if e == "USA":
            v *= {"3.01": 4.9, "3.02": 5.3}.get(c, fim) if c[0] in "123" else cambio[m][0]
        s[e, c] += v
    s["USA", "3.03"] = -sum(v for (e, _), v in s.items() if e == "USA")
    if mes == 12:
        for e, c, v in AJUSTES:
            s[e, c] += v
    lucro = {e: -sum(v for (x, c), v in s.items() if x == e and c[0] in "4567") for e in list(PARTE) + ["HOL"]}
    patrimonio = {e: lucro[e] - sum(v for (x, c), v in s.items() if x == e and c[0] == "3") for e in lucro}
    estoque = sum(float(r["estoque comprado de Alimentos"]) * (fim if r["empresa"] == "USA" else 1) for r in ler("estoquedogrupo") if int(r["mes"]) == mes) * 0.25
    conta = lambda *cs: sum(v for (_, c), v in s.items() if c in cs)
    internas = ("1.03", "1.06", "1.07", "1.10")
    minoria = sum((1 - PARTE[e]) * lucro[e] for e in PARTE)
    equivalencia = -s["HOL", "6.05"]
    lucro_grupo = sum(lucro.values()) - equivalencia - estoque
    ativo = sum(v for (_, c), v in s.items() if c[0] == "1" and c not in internas) - estoque
    passivo = -sum(v for (_, c), v in s.items() if c[0] == "2" and c not in ("2.02", "2.04", "2.07"))
    return {"receita": -conta("4.01"), "lucro do grupo": lucro_grupo, "lucro dos minoritários": minoria, "ativo": ativo, "passivo": passivo, "patrimônio": ativo - passivo,
            "patrimônio dos minoritários": sum((1 - PARTE[e]) * patrimonio[e] for e in PARTE), "sobra entre empresas": conta("1.03", "2.02") + conta("1.06", "2.04") + conta("1.07", "2.07")}


if __name__ == "__main__":
    for m in range(1, 13):
        print(m, {k: round(v) for k, v in consolidar(m).items()})
