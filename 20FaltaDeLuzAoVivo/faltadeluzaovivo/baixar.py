"""Baixa da ANEEL as interrupções de 2024 e 2025 (cerca de 680 MB) para dados/bruto."""
from pathlib import Path
from urllib.request import urlretrieve

BASE = "https://dadosabertos.aneel.gov.br/dataset/ccb25653-f07b-4f28-84c2-62a89d1f5a56/resource/"
ARQUIVOS = {"interrupcoes2024.parquet": "fc5ca52c-329c-4443-a2d6-08ccec711ade/download/interrupcoes-energia-eletrica-2024.parquet",
            "interrupcoes2025.parquet": "691de320-cb3d-471b-b9ec-8c1b86af8c83/download/interrupcoes-energia-eletrica-2025.parquet"}

if __name__ == "__main__":
    pasta = Path(__file__).parent / "dados" / "bruto"
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, fim in ARQUIVOS.items():
        if not (pasta / nome).exists():
            print("baixando", nome)
            urlretrieve(BASE + fim, pasta / nome)
