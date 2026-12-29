"""Mede a noite inteira, já com todos os dados: quantos ficaram sem luz a cada minuto e quanto cada distribuidora demorou para religar."""
import duckdb

from regras import DADOS, PARTE, QUANTAS, SAIDA

NOITE = (DADOS / "noite.parquet").as_posix()


def curva():
    """Consumidores sem luz a cada 5 minutos, contando as faltas que começaram entre 00:30 e 00:35."""
    return duckdb.execute(f"""with e as (select * from '{NOITE}' where inicio >= '2025-10-14 00:30' and inicio < '2025-10-14 00:35'),
        t as (select unnest(generate_series(timestamp '2025-10-14 00:25', timestamp '2025-10-14 05:00', interval 5 minute)) as t)
        select t.t, coalesce(sum(e.consumidores), 0)::bigint from t left join e on e.inicio <= t.t and e.fim > t.t group by 1 order by 1""").fetchall()


def religamento():
    """Minutos até religar 90% dos consumidores atingidos, por distribuidora."""
    return duckdb.execute(f"""with e as (select distribuidora, consumidores, date_diff('second', inicio, fim) / 60.0 as minutos from '{NOITE}' where inicio >= '2025-10-14 00:30' and inicio < '2025-10-14 00:35'),
        a as (select *, sum(consumidores) over (partition by distribuidora order by minutos, consumidores rows unbounded preceding) as soma, sum(consumidores) over (partition by distribuidora) as total from e)
        select a.distribuidora, any_value(total)::bigint as atingidos, any_value(100.0 * total / d.consumidores) as parte, min(minutos) filter (soma >= 0.5 * total) as metade, min(minutos) filter (soma >= 0.9 * total) as quase
        from a join '{(DADOS / 'distribuidoras.parquet').as_posix()}' d using (distribuidora) where total >= {PARTE} * d.consumidores group by 1 order by atingidos desc""").fetchall()


def sem_corrigir_o_fuso():
    """Quantos alertas nacionais sairiam se a hora local fosse tratada como hora de Brasília?"""
    return duckdb.execute(f"""with e as (select distribuidora, consumidores, inicio - to_hours(case distribuidora when 'EAC' then 2 when 'EMT' then 1 when 'EMS' then 1 when 'ERO' then 1 when 'Âmbar Amazonas' then 1 when 'Âmbar Roraima' then 1 else 0 end) as hora from '{NOITE}'),
        j as (select time_bucket(interval 5 minute, hora) as janela, distribuidora, sum(consumidores) as c from e group by 1, 2)
        select janela, count(*) from j join '{(DADOS / 'distribuidoras.parquet').as_posix()}' d using (distribuidora) where c >= {PARTE} * d.consumidores group by 1 having count(*) >= {QUANTAS} order by 1""").fetchall()


if __name__ == "__main__":
    grava = lambda nome, cab, ls: (SAIDA / nome).write_text("\n".join([";".join(cab)] + [";".join(map(str, l)) for l in ls]) + "\n", encoding="utf-8")
    grava("curva.csv", ("instante", "sem luz"), curva()), grava("religamento.csv", ("distribuidora", "atingidos", "parte", "metade", "quase"), religamento())
    grava("semfuso.csv", ("janela", "distribuidoras"), sem_corrigir_o_fuso())
    print(max(curva(), key=lambda x: x[1]), sem_corrigir_o_fuso())
    for l in religamento():
        print(l)
