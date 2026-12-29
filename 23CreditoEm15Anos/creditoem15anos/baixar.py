"""Baixa as séries da API do Banco Central e grava dados/series.csv e dados/observacoes.csv.gz."""
import csv
import gzip
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

DADOS = Path(__file__).parent / "dados"
UF = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split() + ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
# nome: (série de saldo, série de inadimplência); as linhas "todo" são os totais publicados
PF = {"Cheque especial": (20573, 21113), "Pessoal sem consignação": (20574, 21114), "Renegociação de dívidas": (20575, 21115),
      "Consignado privado": (20576, 21116), "Consignado de servidores": (20577, 21117), "Consignado do INSS": (20578, 21118),
      "Veículos": (20581, 21121), "Outros bens": (20582, 21122), "Arrendamento": (20586, 21126), "Cartão de crédito": (20590, 21129), "Desconto de cheques": (20591, 21130),
      "Outros livres": (20592, 21131), "Rural a taxa de mercado": (20607, 21146), "Rural a taxa regulada": (20608, 21147), "Imobiliário": (20612, 21151), "BNDES": (20616, 21155),
      "Microcrédito": (None, 21159), "Outros direcionados": (None, 21160)}
TOTAIS = {"Total geral": (20539, 21082), "Empresas": (20540, 21083), "Pessoas": (20541, 21084), "Pessoas, crédito livre": (20570, 21112), "Pessoas, direcionado": (20606, 21145),
          "Crédito rural": (20609, 21148), "Cartão rotativo": (20587, 21127), "Cartão parcelado": (20588, 21128)}


def catalogo():
    linhas = []
    for grupo, itens in (("modalidade", PF), ("total", TOTAIS)):
        for nome, (s, i) in itens.items():
            linhas += [(c, grupo, "pessoas", nome, m) for c, m in ((s, "saldo"), (i, "inadimplencia")) if c]
    for bloco, publico in enumerate(("pessoas", "empresas", "todos")):
        for n, nome in enumerate(UF):
            estado = n < 27
            saldo = (14002 + 27 * bloco + n) if estado else (14083 + 5 * bloco + n - 27)
            linhas += [(saldo, "estado" if estado else "regiao", publico, nome, "saldo"), (15861 + 32 * bloco + n, "estado" if estado else "regiao", publico, nome, "inadimplencia")]
    return linhas


def baixar(codigo):
    for tentativa in range(6):
        try:
            with urlopen(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json", timeout=60) as r:
                return codigo, json.loads(r.read())
        except (OSError, ValueError):
            time.sleep(2 + tentativa)
    raise RuntimeError(f"série {codigo} não respondeu")


if __name__ == "__main__":
    DADOS.mkdir(exist_ok=True)
    cat = catalogo()
    with open(DADOS / "series.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["codigo", "grupo", "publico", "nome", "medida"])
        w.writerows(cat)
    with ThreadPoolExecutor(5) as ex, gzip.open(DADOS / "observacoes.csv.gz", "wt", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["codigo", "mes", "valor"])
        for codigo, itens in ex.map(baixar, [c[0] for c in cat]):
            for o in itens:
                d, m, a = o["data"].split("/")
                if o["valor"] not in ("", None) and int(a) >= 2004:
                    w.writerow([codigo, f"{a}-{m}-{d}", o["valor"]])
