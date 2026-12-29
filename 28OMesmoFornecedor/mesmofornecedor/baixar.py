"""Baixa do Portal da Transparência as notas fiscais de agosto a outubro de 2026 e as emendas por favorecido (215 MB) para dados/bruto."""
import io
import zipfile
from pathlib import Path
from urllib.request import urlopen

BRUTO = Path(__file__).parent / "dados" / "bruto"
BASE = "https://dadosabertos-download.cgu.gov.br/PortalDaTransparencia/saida/"
QUERO = ("_NFe_NotaFiscal.csv", "EmendasParlamentares_PorFavorecido.csv")

if __name__ == "__main__":
    BRUTO.mkdir(parents=True, exist_ok=True)
    for arq in ("nfe/202608_NFe.zip", "nfe/202609_NFe.zip", "nfe/202610_NFe.zip", "emendas-parlamentares/EmendasParlamentares.zip"):
        z = zipfile.ZipFile(io.BytesIO(urlopen(BASE + arq, timeout=600).read()))
        for nome in z.namelist():
            if nome.endswith(QUERO):
                z.extract(nome, BRUTO)
