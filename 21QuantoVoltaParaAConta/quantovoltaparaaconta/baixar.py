"""Baixa da ANEEL os arquivos completos (cerca de 150 MB) para dados/bruto. Só é preciso para refazer os recortes com preparar.py."""
from pathlib import Path
from urllib.request import urlretrieve

BASE = "https://dadosabertos.aneel.gov.br/dataset/d5f0712e-62f6-4736-8dff-9991f10758a7/resource/"
ARQUIVOS = {"compensacoes.parquet": "51585540-7e99-44b5-92c5-7797f2693ae5/download/indicadores-continuidade-coletivos-compensacao-2020-2029.parquet",
            "indicadores.parquet": "d7f70fb1-725c-4748-afeb-65c6a78df550/download/indicadores-continuidade-coletivos-2020-2029.parquet"}

if __name__ == "__main__":
    pasta = Path(__file__).parent / "dados" / "bruto"
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, fim in ARQUIVOS.items():
        if not (pasta / nome).exists():
            print("baixando", nome)
            urlretrieve(BASE + fim, pasta / nome)
