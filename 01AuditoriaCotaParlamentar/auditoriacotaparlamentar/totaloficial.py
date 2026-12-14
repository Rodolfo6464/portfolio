"""Conta linhas e soma vlrLiquido de cada Ano-AAAA.csv com o módulo csv (independente do banco)."""
import csv, sys, re, os
from decimal import Decimal
for caminho in sys.argv[1:]:
    ano = re.search(r"(\d{4})", os.path.basename(caminho)).group(1)
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f, delimiter=";")
        n, soma = 0, Decimal("0")
        for linha in r:
            n += 1
            soma += Decimal(linha["vlrLiquido"] or "0")
    print(f"{ano};{n};{soma}")
