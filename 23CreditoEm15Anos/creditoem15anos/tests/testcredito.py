"""Refaz em Python puro, a partir dos dados crus, o que o PostgreSQL gravou em saida/."""
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import pytest

RAIZ = Path(__file__).parent.parent
DIRECIONADO = ("Rural a taxa de mercado", "Rural a taxa regulada", "Imobiliário", "BNDES")


def ler(nome):
    return list(csv.DictReader(open(RAIZ / "saida" / f"{nome}.csv", encoding="utf-8"), delimiter=";"))


@pytest.fixture(scope="module")
def base():
    cat = {r["codigo"]: r for r in csv.DictReader(open(RAIZ / "dados" / "series.csv", encoding="utf-8"), delimiter=";")}
    d = defaultdict(dict)
    for r in csv.DictReader(gzip.open(RAIZ / "dados" / "observacoes.csv.gz", "rt", encoding="utf-8"), delimiter=";"):
        c = cat[r["codigo"]]
        d[c["grupo"], c["publico"], c["nome"], c["medida"]][r["mes"]] = float(r["valor"])
    return d


def test_nome_dos_estados_confere_com_as_regioes(base):
    """Se a ordem das siglas estivesse trocada, a soma não bateria com a região publicada."""
    regioes = {"Norte": "AC AP AM PA RO RR TO", "Nordeste": "AL BA CE MA PB PE PI RN SE", "Centro-Oeste": "DF GO MT MS", "Sudeste": "ES MG RJ SP", "Sul": "PR RS SC"}
    for publico in ("pessoas", "empresas", "todos"):
        for r, ufs in regioes.items():
            soma = sum(base["estado", publico, u, "saldo"]["2026-10-01"] for u in ufs.split())
            assert abs(soma - base["regiao", publico, r, "saldo"]["2026-10-01"]) <= 5
            atraso = sum(base["estado", publico, u, "saldo"]["2026-10-01"] * base["estado", publico, u, "inadimplencia"]["2026-10-01"] for u in ufs.split())
            assert abs(atraso / soma - base["regiao", publico, r, "inadimplencia"]["2026-10-01"]) < 0.02


def test_decomposicao_refeita(base):
    ini, fim = "2024-11-01", "2026-11-01"
    nomes = {k[2] for k in base if k[0] == "modalidade" and k[3] == "saldo"}
    c = {m: {n: (base["modalidade", "pessoas", n, "saldo"][m], base["modalidade", "pessoas", n, "inadimplencia"][m] / 100) for n in nomes} for m in (ini, fim)}
    for m in c:
        s, t = base["total", "pessoas", "Pessoas", "saldo"][m], base["total", "pessoas", "Pessoas", "inadimplencia"][m] / 100
        rs = s - sum(v[0] for v in c[m].values())
        c[m]["Demais direcionados"] = (rs, (s * t - sum(a * b for a, b in c[m].values())) / rs)
    T = {m: base["total", "pessoas", "Pessoas", "saldo"][m] for m in c}
    G = {m: base["total", "pessoas", "Pessoas", "inadimplencia"][m] for m in c}
    linhas = {r["nome"]: r for r in ler("decomposicao") if r["meses"] == "24"}
    assert set(linhas) == set(c[fim])
    for n, r in linhas.items():
        (s0, t0), (s1, t1) = c[ini][n], c[fim][n]
        p0, p1 = s0 / T[ini], s1 / T[fim]
        assert abs((p0 + p1) / 2 * (t1 - t0) * 100 - float(r["efeito taxa"])) < 1e-3
        assert abs((p1 - p0) * ((t0 + t1) * 50 - (G[ini] + G[fim]) / 2) - float(r["efeito peso"])) < 1e-3
    assert abs(sum(float(r["efeito taxa"]) + float(r["efeito peso"]) for r in linhas.values()) - (G[fim] - G[ini])) < 2e-3


def test_antecedencia_refeita(base):
    """Cartão na primeira metade, contra o resto da carteira, com a correlação calculada à mão."""
    s, t = (base["modalidade", "pessoas", "Cartão de crédito", m] for m in ("saldo", "inadimplencia"))
    S, T = (base["total", "pessoas", "Pessoas", m] for m in ("saldo", "inadimplencia"))
    meses = sorted(T)
    resto = {m: 100 * (S[m] * T[m] / 100 - s[m] * t[m] / 100) / (S[m] - s[m]) for m in meses}
    val = lambda x, i: x[meses[i]] - x[meses[i - 12]]
    janela = [i for i in range(12, len(meses)) if "2012-03-01" <= meses[i] <= "2019-06-01"]

    def corr(k):
        p = [(val(t, i), val(resto, i + k)) for i in janela if i + k in janela]
        mx, my = (sum(x[j] for x in p) / len(p) for j in (0, 1))
        return sum((a - mx) * (b - my) for a, b in p) / (sum((a - mx) ** 2 for a, _ in p) * sum((b - my) ** 2 for _, b in p)) ** 0.5
    melhor = max(range(-12, 13), key=corr)
    r = next(r for r in ler("antecedencia") if r["periodo"] == "primeira metade" and r["nome"] == "Cartão de crédito")
    assert melhor == int(r["meses de antecedencia"]) and abs(corr(melhor) - float(r["correlacao"])) < 0.006


def test_partes_somam_o_publicado():
    d = [float(r["maior diferenca"]) for r in ler("conferencia")]
    assert d[0] < 0.01 and d[1] < 0.01 and d[2] < 0.01 and d[3] < 0.25


def test_bate_com_o_divulgado(base):
    for nome, esperado in {"Total geral": 5.2, "Pessoas, crédito livre": 8.4, "Pessoas": 6.3}.items():
        assert round(base["total", "pessoas", nome, "inadimplencia"]["2026-11-01"], 1) == esperado
