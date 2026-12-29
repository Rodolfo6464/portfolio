"""Baixa do IBGE o custo do metro quadrado (SINAPI, sem desoneração), por estado e mês, em material e mão de obra."""
from pathlib import Path
from urllib.request import urlopen

URL = "https://servicodados.ibge.gov.br/api/v3/agregados/6586/periodos/201701-202611/variaveis/9327%7C9328%7C9329?localidades=N3%5Ball%5D"

if __name__ == "__main__":
    (Path(__file__).parent / "dados" / "sinapi.json").write_bytes(urlopen(URL, timeout=180).read())
