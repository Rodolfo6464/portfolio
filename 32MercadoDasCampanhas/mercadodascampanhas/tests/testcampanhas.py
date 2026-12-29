"""Refaz os resultados em DuckDB, a partir dos arquivos de dados/, sem usar o PostgreSQL."""
import csv
import gzip
from pathlib import Path

import duckdb
import pytest

RAIZ = Path(__file__).parent.parent
GRAFICA = "('Publicidade por materiais impressos', 'Publicidade por adesivos')"


def ler(nome):
    return list(csv.DictReader(open(RAIZ / "saida" / f"{nome}.csv", encoding="utf-8"), delimiter=";"))


@pytest.fixture(scope="module")
def con():
    c = duckdb.connect()
    for t in ("despesas", "empresas"):
        c.execute(f"create table {t} as select * from read_csv('{(RAIZ / 'dados' / f'{t}.csv.gz').as_posix()}', delim = ';', header = true, types = {{'abertura': 'DATE'}})" if t == "empresas" else f"create table {t} as select * from read_csv('{(RAIZ / 'dados' / f'{t}.csv.gz').as_posix()}', delim = ';', header = true)")
    return c


def test_facebook_igual_ao_divulgado(con):
    """InfoMoney, janeiro de 2025: quase R$ 200 milhões, cerca de 3% do gasto."""
    fb, tudo = con.execute("select sum(valor) filter (plataforma = 'Facebook') / 1e6, sum(valor) / 1e6 from despesas left join empresas on id = empresa").fetchall()[0]
    assert 195 < fb < 205 and 2.8 < 100 * fb / tudo < 3.4


def test_concentracao_da_grafica_refeita(con):
    v = [r[0] for r in con.execute(f"select sum(valor)::double from despesas where empresa is not null and segmento in {GRAFICA} group by empresa order by 1 desc").fetchall()]
    r = next(x for x in ler("concentracao") if x["mercado"] == "Gráfica e adesivos")
    assert len(v) == int(r["empresas"]) and abs(sum(v) / 1e6 - float(r["R$ mi"])) < 0.06
    assert abs(100 * sum(v[:10]) / sum(v) - float(r["dez maiores (%)"])) < 0.06 and round(sum((100 * x / sum(v)) ** 2 for x in v)) == int(r["indice"])


def test_rivais_refeitos_em_python(con):
    d = {}
    for cidade, cand, emp in con.execute(f"select cidade, candidato, empresa from despesas where cargo = 'Prefeito' and empresa is not null and segmento in {GRAFICA}").fetchall():
        d.setdefault(cidade, {}).setdefault(emp, set()).add(cand)
    ok = {c: e for c, e in d.items() if len(set().union(*e.values())) >= 2}
    r = next(x for x in ler("rivais") if x["mercado"] == "Gráfica e adesivos")
    assert len(ok) == int(r["cidades"]) and sum(max(map(len, e.values())) >= 2 for e in ok.values()) == int(r["com rivais na mesma empresa"])


def test_idade_soma_cem_por_cento():
    s = {}
    for r in ler("idade"):
        s[r["mercado"]] = s.get(r["mercado"], 0) + float(r["parte (%)"])
    assert all(abs(v - 100) < 0.05 for v in s.values()) and len(s) == 10


def test_empresa_nova_refeita(con):
    p = con.execute("select 100 * sum(valor) filter (date_diff('day', abertura, mes + interval 14 day) < 365) / sum(valor) from despesas join empresas on id = empresa where abertura is not null and plataforma is null").fetchall()[0][0]
    t = [r for r in ler("idade") if r["mercado"] == "Todos"]
    assert abs(p - float(t[0]["parte (%)"]) - float(t[1]["parte (%)"])) < 0.02


def test_abertura_por_mes_refeita(con):
    x = dict(con.execute("select strftime(date_trunc('month', abertura), '%Y-%m-%d'), count(*) from empresas where plataforma is null group by 1").fetchall())
    assert all(x[r["mes"]] == int(r["empresas"]) for r in ler("abertura"))


def test_estado_nunca_passa_de_cem():
    assert all(0 <= float(r["fica no estado (%)"]) <= 100 for r in ler("estado")) and len(ler("estado")) == 26


def test_sem_nomes_nem_documentos():
    for arq in ("despesas", "empresas"):
        with gzip.open(RAIZ / "dados" / f"{arq}.csv.gz", "rt", encoding="utf-8") as f:
            assert not any(p in f.readline().lower() for p in ("nome", "cpf", "cnpj", "partido", "doc"))
