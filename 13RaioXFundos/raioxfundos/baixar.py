"""Baixa da CVM e do Banco Central tudo o que preparar.py usa (cerca de 420 MB) para dados/bruto."""
import zipfile
from pathlib import Path
from urllib.request import urlopen

CVM = "https://dados.cvm.gov.br/dados/FI/"
PASTA = Path(__file__).parent / "dados" / "bruto"


def lista():
    for ano, meses in ((2024, [12]), (2025, range(1, 13)), (2026, range(1, 12))):
        for mes in meses:
            yield f"diario{ano}{mes:02d}.zip", f"{CVM}DOC/INF_DIARIO/DADOS/inf_diario_fi_{ano}{mes:02d}.zip"
    for ano in range(2019, 2026):
        yield f"extrato{ano}.csv", f"{CVM}DOC/EXTRATO/DADOS/extrato_fi_{ano}.csv"
    yield "extratoatual.csv", f"{CVM}DOC/EXTRATO/DADOS/extrato_fi.csv"
    yield "cdi.json", "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial=01/12/2024&dataFinal=30/11/2026"


if __name__ == "__main__":
    PASTA.mkdir(parents=True, exist_ok=True)
    for nome, url in lista():
        destino = PASTA / nome
        if destino.exists():
            continue
        print("baixando", nome)
        dados = urlopen(url, timeout=300).read()
        if nome.startswith("extrato"):  # a CVM publica em Windows 1252
            dados = dados.decode("cp1252", errors="ignore").encode("utf-8")
        destino.write_bytes(dados)
        if nome.endswith(".zip"):
            zipfile.ZipFile(destino).extractall(PASTA)
            destino.unlink()
