"""Carrega os dados no PostgreSQL, roda os arquivos SQL em ordem e grava as tabelas em saida/.

A conexão vem das variáveis padrão do PostgreSQL: PGHOST, PGPORT, PGUSER, PGDATABASE e PGPASSWORD.
"""
import gzip
from pathlib import Path

import psycopg

AQUI = Path(__file__).parent
TABELAS = ["ritmo", "destinos", "virada", "calendario", "porestado", "potiguar", "tipos", "conferencia"]


def executar(saida=AQUI / "saida"):
    with psycopg.connect("", autocommit=False) as con:
        con.execute((AQUI / "sql" / "01esquema.sql").read_text(encoding="utf-8"))
        for t in ("emendas", "recebimentos", "populacao"):
            caminho = AQUI / "dados" / f"{t}.csv"
            with (open(caminho, "rb") if caminho.exists() else gzip.open(f"{caminho}.gz", "rb")) as f, con.cursor().copy(f"copy chegada.{t} from stdin (format csv, header, delimiter ';')") as c:
                while pedaco := f.read(1 << 20):
                    c.write(pedaco)
        for arq in ("02modelo.sql", "03analise.sql", "04conferencia.sql"):
            con.execute((AQUI / "sql" / arq).read_text(encoding="utf-8"))
        saida.mkdir(exist_ok=True, parents=True)
        for t in TABELAS:
            with open(saida / f"{t}.csv", "wb") as f, con.cursor().copy(f"copy emenda.{t} to stdout (format csv, header, delimiter ';')") as c:
                for b in c:
                    f.write(b)


if __name__ == "__main__":
    executar()
    for t in ("ritmo", "destinos", "conferencia"):
        print(t, (AQUI / "saida" / f"{t}.csv").read_text(encoding="utf-8"), sep="\n")
