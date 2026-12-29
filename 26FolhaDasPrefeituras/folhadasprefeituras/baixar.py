"""Baixa do Siconfi o anexo de gasto com pessoal de cada prefeitura do RN, a lista do IBGE e o IPCA, para dados/."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

DADOS = Path(__file__).parent / "dados"
SICONFI = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rgf?an_exercicio={ano}&in_periodicidade={p}&nr_periodo={n}&co_tipo_demonstrativo={tipo}&no_anexo=RGF-Anexo%2001&co_poder=E&id_ente={ibge}"
ANUAL = (("Q", 3, "RGF"), ("S", 2, "RGF+Simplificado"))
PARCIAL = (("Q", 2, "RGF"), ("S", 1, "RGF+Simplificado"))


def pegar(url):
    for tentativa in range(6):
        try:
            with urlopen(url, timeout=90) as r:
                return json.loads(r.read())
        except (OSError, ValueError):
            time.sleep(3 * (tentativa + 1))
    raise RuntimeError(url)


def relatorio(pedido):
    ibge, ano, (p, n, tipo) = pedido
    arq = DADOS / "bruto" / f"{ibge}_{ano}_{p}{n}.json"
    if not arq.exists():
        arq.write_text(json.dumps(pegar(SICONFI.format(ano=ano, p=p, n=n, tipo=tipo, ibge=ibge))["items"]), encoding="utf-8")


if __name__ == "__main__":
    (DADOS / "bruto").mkdir(parents=True, exist_ok=True)
    mun = pegar("https://servicodados.ibge.gov.br/api/v1/localidades/estados/24/municipios")
    (DADOS / "bruto" / "municipios.json").write_text(json.dumps(mun), encoding="utf-8")
    (DADOS / "ipca.json").write_text(json.dumps(pegar("https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2015&dataFinal=30/11/2026")), encoding="utf-8")
    pedidos = [(m["id"], a, t) for a in range(2018, 2027) for m in mun for t in (PARCIAL if a == 2026 else ANUAL)]
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(relatorio, pedidos))
