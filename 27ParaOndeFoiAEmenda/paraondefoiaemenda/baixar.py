"""Baixa do Portal da Transparência os arquivos de emendas (48 MB) para dados/bruto e a população do IBGE para dados/."""
import io
import zipfile
from pathlib import Path
from urllib.request import urlopen

DADOS = Path(__file__).parent / "dados"
EMENDAS = "https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/emendas-parlamentares/EmendasParlamentares.zip"
IBGE = "https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/2026/variaveis/9324?localidades="

if __name__ == "__main__":
    zipfile.ZipFile(io.BytesIO(urlopen(EMENDAS, timeout=600).read())).extractall(DADOS / "bruto")
    for nome, local in (("popuf", "N3%5Ball%5D"), ("poprn", "N6%5BN3%5B24%5D%5D")):
        (DADOS / f"{nome}.json").write_bytes(urlopen(IBGE + local, timeout=60).read())
