"""Refaz o placar em Python puro, sem usar o código em R. Uso: python tests/conferir.py"""
import csv
import gzip
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import median

RAIZ = Path(__file__).parent.parent
cidade = defaultdict(list)
for r in csv.DictReader(gzip.open(RAIZ / "dados" / "alerta.csv.gz", "rt", encoding="utf-8"), delimiter=";"):
    cidade[r["ibge"]].append((date.fromisoformat(r["inicio"]), int(r["casos"]), int(r["pop"]), int(r["nivel"]), int(r["transmissao"])))
placar = {(r["grupo"], r["regra"], r["periodo"]): r for r in csv.DictReader(open(RAIZ / "saida" / "placar.csv", encoding="utf-8"), delimiter=";")}
sem = timedelta(weeks=1)
for grupo, grande in (("Até 30 mil habitantes", False), ("Mais de 30 mil habitantes", True)):
    for regra, acesa in (("Amarelo ou mais", lambda x: x[3] >= 2), ("Transmissão sustentada", lambda x: x[4] == 1)):
        surtos = avisados = alarmes = certos = 0
        lead = []
        for linhas in cidade.values():
            linhas.sort()
            if (max(x[2] for x in linhas) >= 30000) != grande:
                continue
            c4 = [sum(x[1] for x in linhas[i - 3:i + 1]) if i >= 3 else 0 for i in range(len(linhas))]
            alto = [c >= 10 and 1e5 * c / x[2] >= 300 for c, x in zip(c4, linhas)]
            ini = [i for i in range(26, len(linhas)) if alto[i] and not any(alto[max(0, i - 26):i])]
            luz = [acesa(x) for x in linhas]
            for i in ini:
                if linhas[i][0].year >= 2019:
                    surtos += 1
                    antes = [k for k in range(1, 9) if luz[i - k]]
                    avisados += bool(antes)
                    lead += [max(antes)] if antes else []
            for i in range(26, len(linhas)):
                if luz[i] and not any(luz[i - 8:i]) and not alto[i] and linhas[i][0].year >= 2019:
                    alarmes += 1
                    certos += any(i < j <= i + 8 for j in ini)
        r = placar[grupo, regra, "2019 a 2026"]
        assert surtos == int(r["surtos"]) and alarmes == int(r["alarmes"]), (grupo, regra, surtos, alarmes, r)
        assert abs(100 * avisados / surtos - float(r["avisados (%)"])) < 0.01 and abs(100 * certos / alarmes - float(r["alarmes certos (%)"])) < 0.01
        assert median(lead) == float(r["antecedencia (semanas)"])
        print(grupo, regra, surtos, avisados, alarmes, certos, "igual ao R")
