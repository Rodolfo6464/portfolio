"""Confere o SQL por um segundo caminho, feito em Polars, na amostra do Rio Grande do Norte."""
import sys
from pathlib import Path

import polars as pl
import pytest

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))
import rodar

AMOSTRA = RAIZ / "dados" / "amostra"


@pytest.fixture(scope="module")
def con():
    return rodar.executar()


@pytest.fixture(scope="module")
def cru():
    return pl.concat([pl.read_parquet(p) for p in sorted(AMOSTRA.glob("interrupcoes*.parquet"))], how="vertical_relaxed")


def test_2025_vem_duplicado(cru):
    a = cru.filter(pl.col("NumAno") == 2025)
    assert a.height == 2 * a.unique().height
    b = cru.filter(pl.col("NumAno") == 2024)
    assert b.height == b.unique().height


def test_dec_por_outro_caminho(con, cru):
    d = (cru.unique()
         .with_columns(h=(pl.col("DatFimInterrupcao") - pl.col("DatInicioInterrupcao")).dt.total_seconds() / 3600)
         .filter((pl.col("h") >= 0.05) & (pl.col("IdeMotivoInterrupcao") == 0))
         .group_by(conjunto=pl.col("IdeConjuntoUnidadeConsumidora"),
                   ano=pl.col("DatInicioInterrupcao").dt.year().cast(pl.Int64), mes=pl.col("DatInicioInterrupcao").dt.month().cast(pl.Int64))
         .agg(x=(pl.col("h") * pl.col("NumUnidadeConsumidora")).sum()))
    p = con.sql('select conjunto, ano, mes, "dec refeito" * consumidores as y from painel').pl()
    j = p.join(d, on=["conjunto", "ano", "mes"], how="left").with_columns(pl.col("x").fill_null(0))
    assert j.height == 59 * 24
    assert (j["x"] - j["y"]).abs().max() < 1e-4


def test_bate_com_a_aneel(con):
    pior = con.execute('select max(abs("dec refeito" - dec)) from painel').fetchone()[0]
    assert pior < 0.05


def test_partes_somam_o_total(con):
    for linha in con.execute("from brasil").fetchall():
        assert abs(sum(linha[1:5]) - linha[5]) < 0.03


def test_sem_limpar_dobraria(con):
    x = con.execute("""select sum(atingidos * horas * copias) / sum(atingidos * horas) from interrupcao
                   where ano = 2025 and grupo = 'conta no DEC'""").fetchone()[0]
    assert abs(x - 2) < 1e-9


def test_reproduz(con):
    outro = rodar.executar()
    for t in rodar.TABELAS:
        assert con.execute(f'from "{t}"').fetchall() == outro.execute(f'from "{t}"').fetchall()
