"""Baixa da ANEEL as bases completas (cerca de 780 MB) para dados/completo."""
from pathlib import Path
from urllib.request import urlretrieve

BASE = "https://dadosabertos.aneel.gov.br/dataset/"
INT = BASE + "ccb25653-f07b-4f28-84c2-62a89d1f5a56/resource/"
IND = BASE + "d5f0712e-62f6-4736-8dff-9991f10758a7/resource/"
ARQUIVOS = {
    "interrupcoes2024.parquet": INT + "fc5ca52c-329c-4443-a2d6-08ccec711ade/download/interrupcoes-energia-eletrica-2024.parquet",
    "interrupcoes2025.parquet": INT + "691de320-cb3d-471b-b9ec-8c1b86af8c83/download/interrupcoes-energia-eletrica-2025.parquet",
    "indicadores.parquet": IND + "d7f70fb1-725c-4748-afeb-65c6a78df550/download/indicadores-continuidade-coletivos-2020-2029.parquet",
    "limites.csv": IND + "fd69e1dd-fd66-4269-b60c-cc0b7eb221b4/download/indicadores-continuidade-coletivos-limite.csv",
}

if __name__ == "__main__":
    pasta = Path(__file__).parent / "dados" / "completo"
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, url in ARQUIVOS.items():
        if not (pasta / nome).exists():
            print("baixando", nome)
            urlretrieve(url, pasta / nome)
