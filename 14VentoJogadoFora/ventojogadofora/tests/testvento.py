from pathlib import Path

import duckdb
import polars as pl
import pytest

import analise
import prever

RAIZ = Path(__file__).parent.parent
TEM_BRUTO = any((RAIZ / "dados" / "bruto").glob("restricao*.parquet"))


def test_usina_por_mes_e_estado_somam_igual():
    d = analise.ler("diario")
    a, m = analise.por_ano(d), analise.por_mes(d)
    assert abs(a["cortado"].sum() * 1e3 - m["cortado"].sum()) < 1e-6
    for ano in (2025, 2026):
        u = analise.por_usina(d, ano)
        assert abs(u["cortado"].sum() / 1e3 - a.filter(pl.col("ano") == ano)["cortado"][0]) < 1e-9


def test_motivos_somam_o_total():
    d = analise.ler("diario")
    assert (d["ENE"] + d["CNF"] + d["REL"] - d["cortado"]).abs().max() < 1e-6


def test_tres_tabelas_concordam():
    d, h, m = (analise.ler(n) for n in ("diario", "horario", "motivo"))
    assert abs(d["cortado"].sum() - h["cortado"].sum()) < 1e-3
    assert abs(d["cortado"].sum() - m["cortado"].sum()) < 1e-3


def test_sem_dia_repetido_e_sem_negativo():
    d = analise.ler("diario")
    assert d.select("dia", "usina").is_duplicated().sum() == 0
    assert d["cortado"].min() >= 0
    assert (d["cortado"] <= d["cortadobruto"] + 1e-6).all()


def test_previsao_nao_ve_o_futuro():
    """Mudar o corte de um dia não pode alterar nenhuma variável daquele dia nem dos anteriores."""
    original = pl.read_parquet(analise.DADOS / "diario.parquet")
    dia = pl.date(2026, 6, 10)
    mexido = original.with_columns([pl.when(pl.col("dia") >= dia).then(pl.col(c) * 9 + 5).otherwise(pl.col(c)).alias(c)
                                    for c in ("cortado", "gerado", "ENE", "CNF")])
    antes = prever.base().filter(pl.col("dia") <= dia).sort("dia", "usina")
    ler = pl.read_parquet
    try:
        pl.read_parquet = lambda *a, **k: mexido
        depois = prever.base().filter(pl.col("dia") <= dia).sort("dia", "usina")
    finally:
        pl.read_parquet = ler
    assert antes.select(prever.VARIAVEIS).equals(depois.select(prever.VARIAVEIS))


def test_painel_abre():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60).run()
    assert not app.exception
    app.selectbox[1].select("Conj. Cumaru").run()
    assert not app.exception and app.metric[2].value.startswith("48,4")


@pytest.mark.skipif(not TEM_BRUTO, reason="precisa de python baixar.py")
def test_duckdb_chega_ao_mesmo_numero():
    """Segundo caminho: referência final menos geração, em DuckDB, direto dos arquivos do ONS."""
    r = duckdb.execute(f"""
        select year(din_instante) as ano, sum(greatest(val_geracaoreferenciafinal - val_geracao, 0)) / 2 as mwh
        from read_parquet('{(RAIZ / "dados" / "bruto").as_posix()}/restricao*.parquet', union_by_name = true)
        where id_estado = 'RN' and din_instante < '2026-12-28' group by 1 order by 1""").fetchall()
    a = analise.por_ano(analise.ler("diario"))
    for (ano, mwh), linha in zip(r, a.iter_rows(named=True)):
        assert ano == linha["ano"] and abs(mwh / 1e6 - linha["cortado"]) < 1e-6
