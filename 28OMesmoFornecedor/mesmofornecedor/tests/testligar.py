import csv
import re
from pathlib import Path

import pandas as pd
import pytest

import ligar

RAIZ = Path(__file__).parent.parent


@pytest.fixture(scope="module")
def bases():
    return ligar.carregar()


@pytest.mark.parametrize("a, b", [
    ("L.B.S CONFECCOES E COMERCIO DE MATERIAIS EIRELI", "LBS CONFECCOES E COM. DE MATERIAL LTDA"), ("P&B VIDA HOSPITALAR LTDA ME", "P & B VIDA HOSPITALAR LTDA"),
    ("NETZSCH DO BRASIL IND. COM. LTDA.", "NETZSCH DO BRASIL INDUSTRIA E COMERCIO LTDA"), ("E ANTONINI COMERCIO E SERVIÇOS LTDA", "E ANTONINI COMERCIO E SERVICOS LTDA"), ("AVANTE PNEUS S/A", "AVANTE PNEUS S.A.")])
def test_limpeza_iguala_grafias(a, b):
    assert ligar.limpar(a) == ligar.limpar(b) != ""


def test_limpeza_nao_junta_empresas_diferentes():
    assert ligar.limpar("MT DISTRIBUIDORA LTDA") != ligar.limpar("WT DISTRIBUIDORA LTDA")


def test_placar_refeito_em_python_puro():
    """Refaz o placar do modelo probabilístico com csv e conjuntos, a partir das ligações gravadas."""
    ler = lambda p: list(csv.DictReader(open(p, encoding="utf-8"), delimiter=";"))
    g = {r["id"]: int(r["empresa"]) for r in ler(RAIZ / "dados" / "gabarito.csv")}
    cadastro = {e for i, e in g.items() if i[0] == "C"}
    existem = sum(e in cadastro for i, e in g.items() if i[0] == "N" and e % 2 == 1)
    lig = [r for r in ler(RAIZ / "saida" / "ligacoes.csv") if r["ligado"] == "True"]
    certos = sum(g[r["n"]] == g[r["c"]] for r in lig)
    p = next(r for r in ler(RAIZ / "saida" / "placar.csv") if r["metodo"] == "Modelo probabilístico")
    assert (len(lig), certos, existem) == (int(p["ligados"]), int(p["certos"]), int(p["existentes"]))
    assert abs(100 * certos / len(lig) - float(p["precisao (%)"])) < 1e-3 and abs(100 * certos / existem - float(p["alcance (%)"])) < 1e-3


def test_ligacao_nao_enxerga_o_gabarito(bases):
    a, b = bases
    _, p1 = ligar.candidatos(a, b)
    _, p2 = ligar.candidatos(a.assign(empresa=a["empresa"].sample(frac=1, random_state=1).to_numpy()), b.assign(empresa=0))
    k = ["n", "c", "texto"]
    pd.testing.assert_frame_equal(p1[k].sort_values(k).reset_index(drop=True), p2[k].sort_values(k).reset_index(drop=True))
    assert "empresa" not in Path(ligar.__file__).read_text(encoding="utf-8").split("def modelo")[1].split("def melhor")[0]


def test_um_candidato_por_fornecedor():
    n = pd.read_csv(RAIZ / "saida" / "ligacoes.csv", sep=";")["n"]
    assert n.is_unique


def test_sem_cpf_nem_cnpj():
    for arq in ("notas", "cadastro"):
        t = pd.read_csv(RAIZ / "dados" / f"{arq}.csv", sep=";", dtype=str, keep_default_na=False)
        assert not t["nome"].str.contains(r"\d{9,}|\d{2,3}\.\d{3}\.\d{3}").any() and not re.search("cnpj|cpf|doc", " ".join(t.columns).lower())
