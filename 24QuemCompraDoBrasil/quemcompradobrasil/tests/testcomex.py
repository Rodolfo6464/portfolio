"""Confere os dados, os números do painel e as referências do projeto Power BI."""
import json
import re
from pathlib import Path

import polars as pl
import pytest

import esperado

RAIZ = Path(__file__).parent.parent
MODELO = RAIZ / "painel" / "QuemCompraDoBrasil.SemanticModel" / "definition"
PAGINAS = RAIZ / "painel" / "QuemCompraDoBrasil.Report" / "definition" / "pages"


@pytest.fixture(scope="module")
def t():
    return esperado.tabelas()


def modelo():
    campos = {}
    for arq in (MODELO / "tables").glob("*.tmdl"):
        texto = arq.read_text(encoding="utf-8")
        nome = re.search(r"^table (\S+)", texto, re.M).group(1)
        campos[nome] = {"Column": set(re.findall(r"^\tcolumn (\S+)", texto, re.M)), "Measure": set(re.findall(r"^\tmeasure '(.+?)' =", texto, re.M)), "texto": texto}
    return campos


def test_soma_bate_com_o_total_da_api(t):
    total = pl.read_csv(RAIZ / "dados" / "total.csv", separator=";", try_parse_dates=True)
    x = t["fMensal"].group_by("Data").agg(soma=pl.col("FOB").sum()).join(total, on="Data")
    assert x.height == 95 and (x["soma"] == x["FOB"]).all()


def test_produto_bate_com_o_mensal(t):
    a, b = (t[n].group_by(ano=pl.col("Data").dt.year()).agg(v=pl.col("FOB").sum()).sort("ano") for n in ("fProduto", "fMensal"))
    assert ((a["v"] / b["v"] - 1).abs() < 1e-4).all()


def test_chaves(t):
    assert t["fMensal"].select("Data", "UF", "IdPais").is_duplicated().sum() == 0
    assert t["fProduto"].select("Data", "UF", "IdPais", "IdCapitulo").is_duplicated().sum() == 0
    assert t["dProduto"]["Produto"].is_unique().all() and t["dPais"]["Pais"].is_unique().all()
    for f in ("fMensal", "fProduto"):
        assert set(t[f]["UF"]) <= set(t["dUF"]["UF"]) and set(t[f]["IdPais"]) <= set(t["dPais"]["IdPais"])


def test_concentracao_refeita_em_python_puro(t):
    nomes = dict(t["dPais"].iter_rows())
    soma = {}
    for d, uf, p, v, _ in t["fMensal"].iter_rows():
        if uf == "RN" and d.year == 2026:
            soma[nomes[p]] = soma.get(nomes[p], 0) + v
    total = sum(soma.values())
    r = pl.read_csv(RAIZ / "saida" / "estados.csv", separator=";").filter(pl.col("UF") == "RN").row(0, named=True)
    maior = max(soma, key=soma.get)
    assert maior == r["maior comprador"] and abs(100 * soma[maior] / total - r["parte comprador"]) < 1e-3
    assert abs(sum((v / total) ** 2 for v in soma.values()) * 1e4 - r["indice comprador"]) < 1e-2
    n = acumulado = 0
    for v in sorted(soma.values(), reverse=True):
        if acumulado < 0.8 * total:
            n += 1
        acumulado += v
    assert n == r["80% comprador"]


def test_saida_publicada_e_a_calculada(t):
    s = esperado.tudo()["esperado"]
    gravado = pl.read_csv(RAIZ / "saida" / "esperado.csv", separator=";")
    assert s["medida"].to_list() == gravado["medida"].to_list()
    assert (s["valor"] - gravado["valor"]).abs().max() < 1e-3


def test_visuais_so_usam_campos_que_existem():
    campos, usados = modelo(), 0
    for arq in PAGINAS.rglob("visual.json"):
        v = json.loads(arq.read_text(encoding="utf-8"))
        assert v["name"] == arq.parent.name
        for tipo, tab, prop in re.findall(r'"(Column|Measure)": \{"Expression": \{"SourceRef": \{"Entity": "(.+?)"\}\}, "Property": "(.+?)"\}', json.dumps(v, ensure_ascii=False)):
            assert prop in campos[tab][tipo], (arq.parent.name, tab, prop)
            usados += 1
    assert usados > 40
    ordem = json.loads((PAGINAS / "pages.json").read_text(encoding="utf-8"))["pageOrder"]
    assert set(ordem) == {p.name for p in PAGINAS.iterdir() if p.is_dir()}


def test_medidas_so_usam_colunas_que_existem():
    campos = modelo()
    texto = campos["Medidas"]["texto"]
    assert texto.count("(") == texto.count(")")
    for tab, col in re.findall(r"\b([dfp][A-Z]\w*)\[(\w+)\]", texto):
        assert col in campos[tab]["Column"]
    for med in re.findall(r"(?<![\w'])\[([^\]=]+)\]", texto):
        assert med in campos["Medidas"]["Measure"] | {"Vazia = text", "@Valor"}, med


def test_colunas_do_modelo_iguais_as_do_csv(t):
    for nome, tab in t.items():
        assert modelo()[nome]["Column"] == set(tab.columns)


def test_relacoes_apontam_para_colunas():
    campos = modelo()
    for tab, col in re.findall(r"Column: (\w+)\.(\w+)", (MODELO / "relationships.tmdl").read_text(encoding="utf-8")):
        assert col in campos[tab]["Column"]


def test_identificadores_unicos():
    tags = re.findall(r"lineageTag: (\S+)", "".join(p.read_text(encoding="utf-8") for p in MODELO.rglob("*.tmdl")))
    assert len(tags) == len(set(tags)) > 40
