"""Confere saida/ por um segundo caminho, em DuckDB e Python, direto dos dados carregados."""
import csv
import gzip
from pathlib import Path

import duckdb
import pytest

RAIZ = Path(__file__).parent.parent


def ler(nome):
    return list(csv.DictReader(open(RAIZ / "saida" / f"{nome}.csv", encoding="utf-8"), delimiter=";"))


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect()
    for t in ("emendas", "recebimentos"):
        c.execute(f"create table {t} as select * from read_csv('{(RAIZ / 'dados' / f'{t}.csv.gz').as_posix()}', delim = ';')")
    return c


def test_pago_em_2025_igual_ao_divulgado(con):
    assert round(con.execute("select sum(pago) / 1e9 from emendas where ano = 2025").fetchall()[0][0], 1) == 31.5


def test_conta_da_emenda_fecha():
    for r in ler("ritmo"):
        soma = sum(float(r[k]) for k in ("pago no ano", "pago depois", "cancelado", "pendente"))
        assert abs(soma - float(r["empenhado"])) < 0.03 and float(r["pendente"]) >= 0


def test_pendente_de_2025_igual_ao_inscrito(con):
    i, p = con.execute("select sum(inscrito) / 1e9, sum(empenhado - pago - pago_depois - cancelado) / 1e9 from emendas where ano = 2025").fetchall()[0]
    assert abs(float(i) - float(p)) < 0.02


def test_banco_refeito(con):
    x = dict(con.execute("select mes // 100, 100 * sum(valor) filter (natureza in ('Banco do Brasil', 'Caixa')) / sum(valor) from recebimentos group by 1").fetchall())
    for r in ler("destinos"):
        if r["destino"] == "Banco intermediário":
            assert abs(float(x[int(r["ano"])]) - float(r["parte (%)"])) < 0.06


def test_destinos_somam_tudo(con):
    total = dict(con.execute("select mes // 100, sum(valor) / 1e9 from recebimentos group by 1").fetchall())
    soma = {}
    for r in ler("destinos"):
        soma[int(r["ano"])] = soma.get(int(r["ano"]), 0) + float(r["R$ bi"])
    assert len(soma) == 11 and all(abs(soma[a] - float(total[a])) < 0.01 for a in soma)


def test_calendario_refeito(con):
    x = dict(con.execute("select mes // 100, 100 * sum(valor) filter (mes % 100 <= 7) / sum(valor) from recebimentos group by 1").fetchall())
    for r in ler("calendario"):
        if r["mes"] == "7":
            assert abs(float(x[int(r["ano"])]) - float(r["acumulado (%)"])) < 0.06


def test_todo_municipio_do_rn_foi_ligado():
    linhas = ler("potiguar")
    assert len(linhas) == 167 and all(r["populacao"] for r in linhas) and sum(float(r["R$ mi"]) == 0 for r in linhas) == 0


def test_sem_nomes_nem_documentos():
    for arq in ("emendas", "recebimentos"):
        with gzip.open(RAIZ / "dados" / f"{arq}.csv.gz", "rt", encoding="utf-8") as f:
            cab = f.readline()
            assert not any(p in cab.lower() for p in ("autor", "favorecido", "cpf", "cnpj"))
