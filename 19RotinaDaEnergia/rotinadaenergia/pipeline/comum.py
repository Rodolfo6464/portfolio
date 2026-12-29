from pathlib import Path
import os

RAIZ = Path(os.environ.get("ROTINA_RAIZ", Path(__file__).resolve().parent.parent))
BRUTO = RAIZ / "dados" / "recebido"
BANCO = RAIZ / "dados" / "energia.duckdb"
SAIDA = RAIZ / "saida"
URL = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/balanco_energia_subsistema_ho/BALANCO_ENERGIA_SUBSISTEMA_{ano}.parquet"
PRIMEIRO_ANO = 2025
