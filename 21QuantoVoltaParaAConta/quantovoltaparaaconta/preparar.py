"""Recorta os arquivos da ANEEL para o tamanho do repositório. Mantém as linhas repetidas: tirá-las é trabalho do SQL."""
from pathlib import Path

import duckdb

DADOS = Path(__file__).parent / "dados"
B = (DADOS / "bruto").as_posix()

if __name__ == "__main__":
    con = duckdb.connect()
    colunas = "trim(SigAgente) as distribuidora, IdeConjUndConsumidoras as conjunto, trim(DscConjUndConsumidoras) as nome, SigIndicador as indicador, AnoIndice::int as ano, NumPeriodoIndice::int as periodo, VlrIndiceEnviado as valor"
    # zeros não mudam nenhuma soma e são três quartos do arquivo
    con.execute(f"copy (select {colunas} from '{B}/compensacoes.parquet' where VlrIndiceEnviado > 0 order by all) to '{DADOS.as_posix()}/compensacoes.csv.gz' (header, delimiter ';', compression gzip)")
    con.execute(f"""copy (select {colunas} from '{B}/indicadores.parquet' where SigIndicador in ('NumCon', 'DEC', 'DECINC', 'DECINE', 'DECINO', 'DECIPC', 'DECXN', 'DECXNC', 'DECXP', 'DECXPC')
                    and AnoIndice >= 2023 and VlrIndiceEnviado > 0 order by all) to '{DADOS.as_posix()}/indicadores.csv.gz' (header, delimiter ';', compression gzip)""")
    for n in ("compensacoes", "indicadores"):
        print(n, con.execute(f"select count(*) from '{DADOS.as_posix()}/{n}.csv.gz'").fetchone()[0])
