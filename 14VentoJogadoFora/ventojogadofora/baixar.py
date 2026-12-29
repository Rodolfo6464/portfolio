"""Baixa do ONS os arquivos mensais de restrição das eólicas e o custo marginal (cerca de 215 MB) para dados/bruto."""
from datetime import date
from pathlib import Path
from urllib.request import urlretrieve

BASE = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/"
PASTA = Path(__file__).parent / "dados" / "bruto"


def lista(ate=date(2026, 12, 1)):
    ano, mes = 2021, 10
    while (ano, mes) <= (ate.year, ate.month):
        yield f"restricao{ano}{mes:02d}.parquet", f"{BASE}restricao_coff_eolica_tm/RESTRICAO_COFF_EOLICA_{ano}_{mes:02d}.parquet"
        ano, mes = (ano + 1, 1) if mes == 12 else (ano, mes + 1)
    for a in range(2021, ate.year + 1):
        yield f"cmo{a}.parquet", f"{BASE}cmo_tm/CMO_SEMIHORARIO_{a}.parquet"


if __name__ == "__main__":
    PASTA.mkdir(parents=True, exist_ok=True)
    for nome, url in lista():
        if not (PASTA / nome).exists():
            print("baixando", nome)
            urlretrieve(url, PASTA / nome)
