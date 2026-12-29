"""Separa a noite do apagão e resume os dois anos em janelas de 5 minutos por distribuidora."""
from pathlib import Path

import duckdb

DADOS = Path(__file__).parent / "dados"
INICIO, FIM = "2025-10-13 23:00", "2025-10-14 06:00"

SQL = f"""
create view cru as select distinct * exclude (DatGeracaoConjuntoDados) from read_parquet('{DADOS.as_posix()}/bruto/interrupcoes*.parquet', union_by_name = true);
-- cada distribuidora registra na própria hora local: aqui tudo vira horário de Brasília
create table evento as
with e as (
    select trim(SigAgente) as distribuidora, IdeConjuntoUnidadeConsumidora as conjunto,
           DatInicioInterrupcao + to_hours(case trim(SigAgente) when 'EAC' then 2 when 'EMT' then 1 when 'EMS' then 1 when 'ERO' then 1 when 'Âmbar Amazonas' then 1 when 'Âmbar Roraima' then 1 else 0 end) as inicio,
           date_diff('second', DatInicioInterrupcao, DatFimInterrupcao) as segundos, NumUnidadeConsumidora as consumidores, NumConsumidorConjunto as total
    -- fora as faltas que só atingem a própria unidade consumidora
    from cru where IdeMotivoInterrupcao not in (1, 2, 4) and NumUnidadeConsumidora > 0 and DatFimInterrupcao > DatInicioInterrupcao)
select *, inicio + to_seconds(segundos) as fim from e where inicio >= '2024-01-01' and inicio < '2026-01-01';
create table distribuidoras as
select distribuidora, sum(t)::bigint as consumidores from (select distribuidora, conjunto, median(total) as t from evento group by all) group by 1 having sum(t) >= 100000 order by 1;
create table janelas as
select time_bucket(interval 5 minute, inicio) as janela, distribuidora, sum(e.consumidores)::bigint as atingidos, any_value(d.consumidores) as consumidores
from evento e join distribuidoras d using (distribuidora) group by 1, 2 having sum(e.consumidores) >= 0.002 * any_value(d.consumidores);
create table noite as
select row_number() over (order by inicio, distribuidora, conjunto, segundos, e.consumidores) as id, distribuidora, conjunto, inicio, fim, e.consumidores
from evento e join distribuidoras using (distribuidora) where inicio >= '{INICIO}' and inicio < '{FIM}';
"""

if __name__ == "__main__":
    con = duckdb.connect()
    con.execute("set memory_limit = '5GB'")
    con.execute(SQL)
    for t, ordem in (("distribuidoras", "distribuidora"), ("janelas", "janela, distribuidora"), ("noite", "id")):
        con.execute(f"copy (from {t} order by {ordem}) to '{(DADOS / t).as_posix()}.parquet' (format parquet, compression zstd)")
        print(t, con.execute(f"select count(*) from {t}").fetchone()[0])
