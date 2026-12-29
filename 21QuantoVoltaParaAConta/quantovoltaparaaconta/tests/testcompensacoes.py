"""Confere o PostgreSQL por um segundo caminho, em DuckDB. Precisa de um PostgreSQL acessível pelas variáveis PGHOST, PGUSER etc."""
import csv
from pathlib import Path

import duckdb
import pytest

RAIZ = Path(__file__).parent.parent
psycopg = pytest.importorskip("psycopg")


@pytest.fixture(scope="module")
def pg():
    try:
        con = psycopg.connect("")
        con.execute("select 1 from analise.compensacao limit 1")
    except psycopg.Error:
        pytest.skip("rode python carregar.py com o PostgreSQL ligado")
    return con


@pytest.fixture(scope="module")
def duck():
    con = duckdb.connect()
    con.execute(f"""create table c as select conjunto, indicador, ano, periodo, max(valor) as v, count(*) as n from read_csv('{(RAIZ / 'dados' / 'compensacoes.csv.gz').as_posix()}', delim = ';') group by all""")
    return con


def saida(nome):
    return list(csv.DictReader(open(RAIZ / "saida" / f"{nome}.csv", encoding="utf-8"), delimiter=";"))


def test_total_por_ano_igual(pg, duck):
    a = pg.execute("select ano, sum(valor)::float8 from analise.linha where medida = 'valor' group by 1 order by 1").fetchall()
    b = duck.execute("select ano, sum(v) from c where indicador like 'PG%' group by 1 order by 1").fetchall()
    assert len(a) == 7 and all(x[0] == y[0] and abs(x[1] - y[1]) < 1 for x, y in zip(a, b))


def test_somar_sem_limpar_quase_dobra(duck):
    limpo, sujo = duck.execute("select sum(v), sum(v * n) from c where indicador like 'PG%' and ano = 2025").fetchone()
    assert sujo / limpo > 1.7


def test_toda_sigla_foi_traduzida(pg):
    assert pg.execute("select count(*) from analise.tipo").fetchone()[0] == pg.execute("select count(distinct indicador) from chegada.compensacoes").fetchone()[0]
    assert pg.execute("select count(*) from analise.tipo where motivo = 'emergência'").fetchone()[0] == 16
    assert pg.execute("select count(*) from analise.linha where motivo = 'emergência' and ano < 2026").fetchone()[0] == 0


def test_bate_com_o_divulgado():
    for r in saida("oficial"):
        assert abs(float(r["diferenca (%)"])) < 0.5
        assert abs(float(r["compensacoes (mi)"]) - float(r["divulgadas (mi)"])) < 0.25


def test_horas_batem_com_o_projeto_12():
    """O projeto 12 refez as horas a partir de cada interrupção; aqui elas vêm dos indicadores publicados."""
    h = {r["distribuidora"]: float(r["horas sem luz"]) for r in saida("porhora")}
    for d, esperado in {"COSERN": 6.86, "CEMIG-D": 14.35, "ENEL CE": 15.93, "LIGHT SESA": 12.34, "Neoenergia PE": 16.10}.items():
        assert abs(h[d] - esperado) < 0.15


def test_funcao_soma_o_total_da_distribuidora(pg):
    f = pg.execute("select sum(reais)::float8 from analise.devolucao('COSERN', 2025)").fetchone()[0]
    assert abs(f / 1e6 - float(next(r for r in saida("potiguar") if r["ano"] == "2025")["milhoes"])) < 0.01


def test_perfil_soma_o_total_dos_consumidores(pg):
    a = sum(float(r["milhoes"]) for r in saida("perfil"))
    b = pg.execute("select sum(valor)::float8 / 1e6 from analise.linha where ano = 2025 and medida = 'valor' and quem = 'consumidor'").fetchone()[0]
    assert abs(a - b) < 0.5
