"""Carrega no DuckDB só os dias novos ou corrigidos pelo ONS. Rodar duas vezes não duplica nada."""
import argparse
from datetime import date

import duckdb

from comum import BANCO, BRUTO

PREPARO = """
create schema if not exists bruto;
create table if not exists bruto.balanco (dia date, instante timestamp, subsistema varchar, hidraulica double, termica double, eolica double, solar double,
                                          carga double, intercambio double, carregadoem date);
create table if not exists bruto.cargas (dia date, assinatura varchar, linhas int, carregadoem date, versao int);
"""


def carregar(dia, banco=BANCO):
    con = duckdb.connect(str(banco))
    con.execute(PREPARO)
    arquivos = [p.as_posix() for p in sorted(BRUTO.glob("balanco*.parquet"))]
    con.execute("""create temp table novo as
        select din_instante::date as dia, din_instante as instante, id_subsistema as subsistema, val_gerhidraulica as hidraulica, val_gertermica as termica,
               val_gereolica as eolica, val_gersolar as solar, val_carga as carga, val_intercambio as intercambio
        from read_parquet(?, union_by_name = true)""", [arquivos])
    # assinatura do conteúdo de cada dia: se mudou, o ONS corrigiu o dado
    con.execute("""create temp table mudou as
        with n as (select dia, count(*) as linhas, md5(string_agg(concat_ws('|', instante, trim(subsistema), hidraulica, termica, eolica, solar, carga, intercambio), ';' order by instante, trim(subsistema))) as assinatura
                   from novo group by dia),
        v as (select dia, arg_max(assinatura, versao) as assinatura, max(versao) as versao from bruto.cargas group by dia)
        select n.*, coalesce(v.versao, 0) + 1 as versao from n left join v using (dia) where v.assinatura is distinct from n.assinatura""")
    con.execute("begin")
    con.execute("delete from bruto.balanco where dia in (select dia from mudou)")
    con.execute("insert into bruto.balanco select novo.*, ? from novo where dia in (select dia from mudou)", [dia])
    con.execute("insert into bruto.cargas select dia, assinatura, linhas, ?, versao from mudou", [dia])
    con.execute("commit")
    novos, corrigidos = con.execute("select count(*) filter (versao = 1), count(*) filter (versao > 1) from mudou").fetchone()
    con.close()
    return novos, corrigidos


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dia", type=date.fromisoformat, default=date.today())
    print("dias novos: %d, dias corrigidos: %d" % carregar(p.parse_args().dia))
