import os, subprocess, sys
import numpy as np, pandas as pd, pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, RAIZ)
import camadas as k, miniatura, perguntas
from pyspark.sql import functions as F

@pytest.fixture(scope="session")
def mini(tmp_path_factory):
    t = tmp_path_factory.mktemp("mini"); total, plantado = miniatura.criar(f"{t}/zips")
    r = subprocess.run([sys.executable, "rodar.py", f"{t}/zips", f"{t}/lago", f"{t}/saida"], cwd=RAIZ, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-2000:]
    return t, total, plantado

@pytest.fixture(scope="session")
def spark(): s = k.sessao("1g", 2, 2); yield s; s.stop()

def ler(t, n): return pd.read_csv(f"{t}/saida/{n}.csv", sep=";")

def test_defeitos_plantados_sao_contados_um_a_um(mini):
    t, total, plantado = mini; q = ler(t, "qualidade").set_index("resultado")["count"].to_dict()
    assert q.pop("passou") == total - sum(plantado.values()); assert q == plantado

def test_empresa_repetida_nao_duplica_estabelecimento(mini):
    p = ler(mini[0], "prata").set_index("item").linhas
    assert p["empresa repetida no cadastro, unificada"] == 1; assert p["CNPJ repetido"] == 0; assert p["estabelecimentos na prata"] == p["linhas que deveriam entrar"]

def test_dado_pessoal_nao_entra_nem_no_bronze(mini, spark):
    for tabela in ("estabelecimentos", "empresas", "simples"):
        assert not {"fantasia", "razao social", "email", "telefone1", "logradouro", "cep"} & set(spark.read.parquet(f"{mini[0]}/lago/bronze/{tabela}").columns)

def test_digito_do_cnpj_com_numero_e_com_letra(spark):
    # 00.000.000/0001-91 é o do Banco do Brasil; 12.ABC.345/01DE-35 é o exemplo publicado pela Receita para o formato novo
    d = spark.createDataFrame([("000000000001", "91"), ("12ABC34501DE", "35")], ["n", "dv"])
    assert all(r.dv == r.c for r in d.withColumn("c", k.digitos(F.col("n"))).collect())

def test_soma_das_cidades_bate_com_a_situacao(mini):
    s, c = ler(mini[0], "situacao"), ler(mini[0], "cidade"); assert s[s.situacao == 2]["count"].sum() == c.ativos.sum()

def test_esperado_com_taxa_igual_em_todas():
    n = 60; pop = np.linspace(5000, 90000, n).astype(int)
    c = pd.DataFrame({"ibge": range(n), "cidade": "x", "uf": "RN", "populacao": pop, "loja": pop / 1000})
    r = perguntas.esperado(c, ["loja"]); assert np.allclose(r.esperado, r.populacao / 1000)

def test_resultado_real_e_coerente():
    s = pd.read_csv(f"{RAIZ}/saida/situacao.csv", sep=";"); q = pd.read_csv(f"{RAIZ}/saida/qualidade.csv", sep=";").set_index("resultado")["count"]
    p = pd.read_csv(f"{RAIZ}/saida/prata.csv", sep=";").set_index("item").linhas
    assert s["count"].sum() == q["passou"] == p["estabelecimentos na prata"]; assert p["CNPJ repetido"] == 0
