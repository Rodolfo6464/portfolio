from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import previsao as p

SAIDA = Path(__file__).parent.parent / "saida"


@pytest.fixture(scope="module")
def dados():
    return p.base()


@pytest.fixture(scope="module")
def rodada(dados):
    return p.prever(*dados, pd.Timestamp("2024-11-01"))


def test_base_bate_com_o_projeto_16(dados):
    """Mortos e feridos graves de 2025, conferidos na base por acidente e na base por pessoa."""
    y = dados[0]
    assert y[(y["unique_id"] == "Brasil") & (y["ds"].dt.year == 2025)]["y"].sum() == 6043 + 20018


def test_historico_e_coerente(dados):
    y, S, tags = dados
    t = y.assign(n=y["unique_id"].str.count("/")).groupby(["ds", "n"])["y"].sum().unstack()
    assert (t[0] == t[1]).all() and (t[0] == t[2]).all()
    assert len(tags["pais/regiao/estado"]) == 27 and t.shape[0] == 239


def test_previsao_ajustada_fecha(rodada):
    l = p.longo(rodada)
    l = l[l["ajuste"] != "sem ajuste"].assign(n=lambda x: x["unique_id"].str.count("/"))
    t = l.groupby(["modelo", "ajuste", "ds", "n"])["previsto"].sum().unstack()
    assert np.abs(t[0] - t[1]).max() < 1e-6 and np.abs(t[0] - t[2]).max() < 1e-6


def test_combinacao_simples_refeita_com_algebra(dados, rodada):
    """Projeção de mínimos quadrados feita à mão: S (S'S)^-1 S' vezes a previsão."""
    _, S, _ = dados
    ids = S["unique_id"].tolist()
    M = S.drop(columns="unique_id").to_numpy(dtype=float)
    P = M @ np.linalg.inv(M.T @ M) @ M.T
    bruto = rodada.pivot(index="unique_id", columns="ds", values="ETS").loc[ids].to_numpy()
    lib = rodada.pivot(index="unique_id", columns="ds", values="ETS/MinTrace_method-ols").loc[ids].to_numpy()
    assert np.abs(P @ bruto - lib).max() < 1e-6


def test_nao_usa_dados_depois_do_corte(dados, rodada):
    y, S, tags = dados
    mexido = y.copy()
    mexido.loc[mexido["ds"] > "2024-11-01", "y"] *= 5
    r = p.prever(mexido, S, tags, pd.Timestamp("2024-11-01"))
    c = [x for x in rodada.columns if "/" in x or x in p.MODELOS]
    assert np.abs(r.sort_values(["unique_id", "ds"])[c].to_numpy() - rodada.sort_values(["unique_id", "ds"])[c].to_numpy()).max() < 1e-9


def test_placar_publicado_reproduz(dados):
    d = pd.read_csv(SAIDA / "testedetalhe.csv", sep=";")
    d = d[(d["modelo"] == "MesmoMes") & (d["unique_id"] == "Brasil")]
    h = dados[0].query("unique_id == 'Brasil'").set_index("ds")["y"]
    antes = h.reindex(pd.to_datetime(d["ds"]) - pd.DateOffset(years=1)).to_numpy()
    assert np.abs(antes - d["previsto"]).max() < 1e-6
    t = pd.read_csv(SAIDA / "teste.csv", sep=";")
    assert abs(100 * (d["previsto"] - d["y"]).abs().sum() / d["y"].sum() - t[(t["modelo"] == "MesmoMes")]["pais"].iloc[0]) < 1e-3
