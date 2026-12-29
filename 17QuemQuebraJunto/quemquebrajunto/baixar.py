"""Baixa da CVM as carteiras de junho de 2026 e os informes diários usados no teste (cerca de 65 MB) para dados/bruto."""
import io
import zipfile
from pathlib import Path
from urllib.request import urlopen

BASE = "https://dados.cvm.gov.br/dados/FI/DOC/"
PASTA = Path(__file__).parent / "dados" / "bruto"

if __name__ == "__main__":
    for url, destino in [(BASE + "CDA/DADOS/cda_fi_202606.zip", PASTA / "cda")] + [(f"{BASE}INF_DIARIO/DADOS/inf_diario_fi_{m}.zip", PASTA) for m in (202606, 202607, 202610)]:
        destino.mkdir(parents=True, exist_ok=True)
        print("baixando", url)
        zipfile.ZipFile(io.BytesIO(urlopen(url, timeout=300).read())).extractall(destino)
