"""Tira nomes e documentos dos arquivos do Portal e grava as tabelas que o PostgreSQL carrega.

Autores, pessoas e empresas não entram: cada emenda vira um número, e cada favorecido, só o tipo dele.
"""
import json
from pathlib import Path

import duckdb

DADOS = Path(__file__).parent / "dados"
NUM = "cast(replace(\"{}\", ',', '.') as decimal(18, 2))"


def ler(arq):
    return f"read_csv('{(DADOS / 'bruto' / arq).as_posix()}', delim = ';', quote = '\"', escape = '\"', encoding = 'latin-1', all_varchar = true, header = true, strict_mode = false, max_line_size = 10000000)"


def preparar():
    con = duckdb.connect()
    con.execute(f"create table e as select * from {ler('EmendasParlamentares.csv')}")
    con.execute(f"create table v as select * from {ler('EmendasParlamentares_PorFavorecido.csv')}")
    con.execute("""create table chave as select codigo, row_number() over (order by codigo) as id
        from (select "Código da Emenda" as codigo from e union select "Código da Emenda" from v) where codigo <> 'Sem informação'""")
    n = lambda c: NUM.format(c)
    con.execute(f"""copy (select k.id, cast("Ano da Emenda" as int) as ano, "Tipo de Emenda" as tipo, "Nome Função" as funcao,
            sum({n('Valor Empenhado')}) as empenhado, sum({n('Valor Pago')}) as pago, sum({n('Valor Restos A Pagar Inscritos')}) as inscrito, sum({n('Valor Restos A Pagar Cancelados')}) as cancelado, sum({n('Valor Restos A Pagar Pagos')}) as pago_depois
        from e left join chave k on k.codigo = e."Código da Emenda" group by all order by all) to '{(DADOS / 'emendas.csv.gz').as_posix()}' (delimiter ';')""")
    con.execute(f"""copy (select k.id, "Tipo de Emenda" as tipo, "Ano/Mês" as mes, case when "Favorecido" = 'BANCO DO BRASIL SA' then 'Banco do Brasil' when "Favorecido" like 'CAIXA ECONOMICA FEDERAL%' then 'Caixa' else coalesce("Natureza Jurídica", 'Sem informação') end as natureza,
            "Tipo Favorecido" as pessoa, nullif("UF Favorecido", '-1') as uf, case when "UF Favorecido" = 'RN' then "Município Favorecido" end as municipio_rn, count(*) as linhas, sum({n('Valor Recebido')}) as valor
        from v left join chave k on k.codigo = v."Código da Emenda" group by all order by all) to '{(DADOS / 'recebimentos.csv.gz').as_posix()}' (delimiter ';')""")
    pop = []
    for arq, nivel in (("popuf", "uf"), ("poprn", "municipio")):
        for s in json.loads((DADOS / f"{arq}.json").read_text(encoding="utf-8"))[0]["resultados"][0]["series"]:
            pop.append((nivel, s["localidade"]["id"], s["localidade"]["nome"].removesuffix(" - RN"), int(next(iter(s["serie"].values())))))
    with open(DADOS / "populacao.csv", "w", encoding="utf-8", newline="") as f:
        f.write("nivel;codigo;nome;populacao\n" + "".join(";".join(map(str, p)) + "\n" for p in pop))
    for t in ("emendas", "recebimentos"):
        print(t, con.execute(f"select count(*) from '{(DADOS / f'{t}.csv.gz').as_posix()}'").fetchall()[0][0])


if __name__ == "__main__":
    preparar()
