"""Confere os dados, os números do painel e as referências do projeto Power BI."""
import json
import re
from pathlib import Path

import polars as pl
import pytest

import esperado

RAIZ = Path(__file__).parent.parent
MODELO = RAIZ / "painel" / "FolhaDasPrefeituras.SemanticModel" / "definition"
PAGINAS = RAIZ / "painel" / "FolhaDasPrefeituras.Report" / "definition" / "pages"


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


def test_chaves(t):
    assert t["fGestao"].select("IdMunicipio", "Ano").is_duplicated().sum() == 0
    assert t["dMunicipio"].height == 167 and t["dMunicipio"]["Municipio"].is_unique().all()
    assert set(t["fGestao"]["IdMunicipio"]) <= set(t["dMunicipio"]["IdMunicipio"])


def test_percentual_informado_igual_ao_recalculado():
    if not (RAIZ / "dados" / "bruto").exists():
        pytest.skip("rode python baixar.py para ter os relatórios originais")
    import preparar
    x = preparar.ler().drop_nulls("Informado")
    assert x.height > 1400 and ((100 * x["Pessoal"] / x["Receita"] - x["Informado"]).abs() < 0.011).all()


def test_faixas_de_2026_iguais_as_da_imprensa():
    """Agora RN, 29/11/2026: 14 acima do limite, 8 no prudencial, 14 no alerta, 128 abaixo, mediana de 43,17%."""
    m = pl.read_csv(RAIZ / "saida" / "municipios.csv", separator=";")
    n = dict(m["situacao"].value_counts().iter_rows())
    assert n == {"Acima do limite": 14, "Prudencial": 8, "Alerta": 14, "Abaixo do alerta": 128}
    assert round(m["percentual"].median(), 2) == 43.17
    p = dict(zip(m["Municipio"], m["percentual"].round(2)))
    for nome, valor in {"Pureza": 72.46, "Rio do Fogo": 61.10, "Caicó": 59.91, "Bento Fernandes": 59.33, "Ceará-Mirim": 54.88, "Ipanguaçu": 53.42, "Passa e Fica": 51.49, "São José de Mipibu": 51.28, "Espírito Santo": 49.00}.items():
        assert p[nome] == valor


def test_crescimento_real_refeito(t):
    f = t["fGestao"].filter(pl.col("Ano") <= 2025)
    sempre = [i for i, g in f.group_by("IdMunicipio") if g.height == 8]
    soma = lambda ano, c: sum(r[c] * r["FatorIPCA"] for r in f.iter_rows(named=True) if (r["IdMunicipio"],) in sempre and r["Ano"] == ano)
    r = pl.read_csv(RAIZ / "saida" / "real.csv", separator=";").row(-1, named=True)
    assert abs(100 * soma(2025, "Pessoal") / soma(2018, "Pessoal") - r["ipessoal"]) < 1e-3
    assert abs(100 * soma(2025, "Receita") / soma(2018, "Receita") - r["ireceita"]) < 1e-3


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
    assert len(tags) == len(set(tags)) >= 40
