"""Baixa da API do Comex Stat as exportações por estado, país e capítulo, para dados/bruto."""
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

BRUTO = Path(__file__).parent / "dados" / "bruto"
API = "https://api-comexstat.mdic.gov.br/general?language=pt"
ANOS, ULTIMO_MES = range(2019, 2027), "2026-11"


def consultar(mensal, detalhes, ano):
    corpo = {"flow": "export", "monthDetail": mensal, "period": {"from": f"{ano}-01", "to": min(f"{ano}-12", ULTIMO_MES)}, "filters": [], "details": detalhes, "metrics": ["metricFOB", "metricKG"]}
    for tentativa in range(8):
        try:
            with urlopen(Request(API, json.dumps(corpo).encode(), {"Content-Type": "application/json"}), timeout=180) as r:
                return json.loads(r.read())["data"]["list"]
        except OSError:
            time.sleep(10 + 5 * tentativa)
    raise RuntimeError(f"a API não respondeu para {ano}")


if __name__ == "__main__":
    BRUTO.mkdir(parents=True, exist_ok=True)
    for ano in ANOS:
        for nome, mensal, detalhes in (("ano", False, ["state", "country", "chapter"]), ("mes", True, ["state", "country"]), ("tot", True, [])):
            arq = BRUTO / f"{nome}{ano}.json"
            if not arq.exists():
                arq.write_text(json.dumps(consultar(mensal, detalhes, ano)), encoding="utf-8")
                time.sleep(4)
