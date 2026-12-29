"""Confere os dados, os números do painel e as referências do projeto Power BI."""
import json
import re
from pathlib import Path

import polars as pl
import pytest

import esperado

RAIZ = Path(__file__).parent.parent
MODELO = RAIZ / "painel" / "RaioXFundos.SemanticModel" / "definition"
PAGINAS = RAIZ / "painel" / "RaioXFundos.Report" / "definition" / "pages"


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


def test_chaves_e_datas(t):
    f, m, c = t
    assert f["IdFundo"].is_unique().all() and f["CNPJ"].is_unique().all()
    assert m.select("IdFundo", "Data").is_duplicated().sum() == 0
    assert set(m["IdFundo"]) == set(f["IdFundo"])
    assert c.height == 23 and c["Data"].max() == m["Data"].max()


def test_fundo_de_tesouro_selic_anda_junto_com_o_cdi(t):
    f, m, _ = t
    p = esperado.por_fundo(f, m).filter(pl.col("Fundo").str.contains("SELIC") & (pl.col("TaxaAdm") == 0))
    assert p.height >= 2
    assert p["diferenca"].abs().max() < 0.006


def test_cdi_por_fundo_igual_ao_cdi_do_periodo(t):
    f, m, c = t
    p = esperado.por_fundo(f, m).filter(pl.col("Situacao") == "Ativo")
    assert (p["cdi"] - c["Fator"].product()).abs().max() < 1e-7


def test_patrimonio_fecha_com_cota_e_fluxo(t):
    """Patrimônio do mês = patrimônio anterior x fator + captação líquida, com folga para o rendimento dentro do mês."""
    f, m, _ = t
    x = (m.sort("IdFundo", "Data").with_columns(antes=pl.col("Patrimonio").shift(1).over("IdFundo")).drop_nulls("antes").filter(pl.col("antes") > 1e6)
         .with_columns(conta=pl.col("antes") * pl.col("Fator") + pl.col("Captacao") - pl.col("Resgate"), giro=(pl.col("Captacao") + pl.col("Resgate")) / pl.col("antes")).filter(pl.col("giro") < 0.05))
    assert x.height > 10000
    assert ((x["conta"] / x["Patrimonio"] - 1).abs() < 0.01).mean() > 0.98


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
    for tab, col in re.findall(r"\b(dFundo|fMensal|fCDI|dCalendario)\[(\w+)\]", texto):
        assert col in campos[tab]["Column"]
    for med in re.findall(r"(?<![\w'])\[([^\]=]+)\]", texto):
        assert med in campos["Medidas"]["Measure"] | {"Vazia = text"}, med


def test_colunas_do_modelo_iguais_as_do_csv(t):
    for nome, tab in zip(("dFundo", "fMensal", "fCDI"), t):
        assert modelo()[nome]["Column"] == set(tab.columns)


def test_relacoes_apontam_para_colunas():
    campos = modelo()
    for tab, col in re.findall(r"Column: (\w+)\.(\w+)", (MODELO / "relationships.tmdl").read_text(encoding="utf-8")):
        assert col in campos[tab]["Column"]


def test_identificadores_unicos():
    tags = re.findall(r"lineageTag: (\S+)", "".join(p.read_text(encoding="utf-8") for p in MODELO.rglob("*.tmdl")))
    assert len(tags) == len(set(tags)) > 40
