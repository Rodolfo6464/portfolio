"""Executa os cinco arquivos SQL em ordem no DuckDB e grava as tabelas em saida/.

python rodar.py            usa a amostra do Rio Grande do Norte que vem na pasta dados
python rodar.py completo   usa a base do Brasil inteiro, depois de python baixar.py
"""
import sys
from pathlib import Path

import duckdb

AQUI = Path(__file__).parent
TABELAS = ["repeticao", "conferencia", "divergentes", "lacunas", "conferencia sem lacunas", "brasil", "distribuidoras", "limites",
           "meses", "causas", "concentracao", "potiguar"]


def fontes(completo):
    pasta = AQUI / "dados" / ("completo" if completo else "amostra")
    lista = lambda padrao: "[" + ", ".join(f"'{p.as_posix()}'" for p in sorted(pasta.glob(padrao))) + "]"
    return {"{interrupcoes}": lista("interrupcoes*.parquet"), "{indicadores}": lista("indicadores.parquet"),
            "{limites}": lista("limites.csv")}


def executar(completo=False, saida=None, banco=":memory:"):
    con = duckdb.connect(banco)
    con.execute("set preserve_insertion_order = false")
    troca = fontes(completo)
    for arquivo in sorted((AQUI / "sql").glob("*.sql")):
        sql = arquivo.read_text(encoding="utf-8")
        for chave, valor in troca.items():
            sql = sql.replace(chave, valor)
        con.execute(sql)
    if saida:
        saida.mkdir(exist_ok=True, parents=True)
        for t in TABELAS:
            destino = (saida / (t.replace(' ', '') + '.csv')).as_posix()
            con.execute(f'copy "{t}" to \'{destino}\' (header, delimiter \';\')')
    return con


if __name__ == "__main__":
    completo = "completo" in sys.argv[1:]
    con = executar(completo, AQUI / "saida" / ("brasil" if completo else "amostra"))
    print(con.sql("from repeticao"), con.sql("from conferencia"), con.sql("from brasil"), con.sql("from limites"), sep="\n")
