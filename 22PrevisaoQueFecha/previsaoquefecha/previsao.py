"""Prevê as vítimas graves (mortos e feridos graves) nas rodovias federais por estado, região e país, com soma coerente.

Validação: 12 meses a partir de dezembro de 2022 e de 2023, para escolher o método. Teste: a partir de dezembro de 2024 e de 2025, nunca usados na escolha.
"""
import logging
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from hierarchicalforecast.core import HierarchicalReconciliation
from hierarchicalforecast.methods import BottomUp, MinTrace, TopDown
from hierarchicalforecast.utils import aggregate
from statsforecast import StatsForecast
from statsforecast.models import AutoARIMA, AutoETS, AutoTheta, SeasonalNaive

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)
AQUI = Path(__file__).parent
SAIDA = AQUI / "saida"
REGIAO = {**dict.fromkeys(["AC", "AM", "AP", "PA", "RO", "RR", "TO"], "Norte"), **dict.fromkeys(["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"], "Nordeste"),
          **dict.fromkeys(["DF", "GO", "MS", "MT"], "Centro Oeste"), **dict.fromkeys(["ES", "MG", "RJ", "SP"], "Sudeste"), **dict.fromkeys(["PR", "RS", "SC"], "Sul")}
NIVEIS = [["pais"], ["pais", "regiao"], ["pais", "regiao", "estado"]]
NOMES = {"pais": "País", "pais/regiao": "Regiões", "pais/regiao/estado": "Estados"}
VALIDACAO, TESTE = ["2022-11-01", "2023-11-01"], ["2024-11-01", "2025-11-01"]
MODELOS = {"MesmoMes": "Mesmo mês do ano anterior", "ETS": "Suavização exponencial", "ARIMA": "ARIMA", "Theta": "Theta", "Media": "Média dos três"}
AJUSTES = {"sem ajuste": "sem ajuste", "BottomUp": "somar os estados", "TopDown_method-forecast_proportions": "dividir o país", "MinTrace_method-ols": "combinação simples", "MinTrace_method-mint_shrink": "combinação ótima"}


def base():
    t = pd.read_csv(AQUI / "dados" / "vitimas.csv", sep=";", keep_default_na=False)
    t["y"] = t["mortos"].astype(int) + t["graves"].astype(int)
    t["ds"] = pd.to_datetime(dict(year=t["ano"].astype(int), month=t["mes"].astype(int), day=1))
    grade = pd.MultiIndex.from_product([sorted(REGIAO), pd.date_range(t["ds"].min(), t["ds"].max(), freq="MS")], names=["uf", "ds"])
    t = t.set_index(["uf", "ds"])["y"].reindex(grade, fill_value=0).reset_index()
    t["pais"], t["regiao"], t["estado"] = "Brasil", t["uf"].map(REGIAO), t["uf"]
    return aggregate(t[["pais", "regiao", "estado", "ds", "y"]], NIVEIS)


def prever(y, S, tags, corte, h=12, final=False):
    """Prevê com cada modelo e aplica cada forma de ajuste. Só usa dados até o corte."""
    treino = y[y["ds"] <= corte]
    sf = StatsForecast(models=[SeasonalNaive(12, alias="MesmoMes"), AutoETS(season_length=12, alias="ETS"), AutoARIMA(season_length=12, alias="ARIMA"), AutoTheta(season_length=12, alias="Theta")], freq="MS", n_jobs=1)
    p = sf.forecast(df=treino, h=h, fitted=True)
    dentro = sf.forecast_fitted_values()
    for t in (p, dentro):
        t["Media"] = t[["ETS", "ARIMA", "Theta"]].mean(axis=1)
    p[list(MODELOS)] = p[list(MODELOS)].clip(lower=0)
    rec = HierarchicalReconciliation([BottomUp(), TopDown(method="forecast_proportions"), MinTrace(method="ols"), MinTrace(method="mint_shrink")])
    r = rec.reconcile(Y_hat_df=p, Y_df=dentro, S_df=S, tags=tags)
    r["corte"] = corte
    return r if final else r.merge(y, on=["unique_id", "ds"])


def longo(r):
    """Uma linha por série, mês, modelo e ajuste."""
    fixas = ["unique_id", "ds", "corte", "y"]
    colunas = [c for c in r.columns if c not in fixas]
    t = r.melt(id_vars=[c for c in fixas if c in r.columns], value_vars=colunas, var_name="metodo", value_name="previsto")
    t[["modelo", "ajuste"]] = t["metodo"].str.split("/", n=1, expand=True)
    t["ajuste"] = t["ajuste"].fillna("sem ajuste")
    return t.drop(columns="metodo")


def placar(t, tags):
    """Erro absoluto dividido pelo total real, por nível."""
    nivel = {s: n for n, ss in tags.items() for s in ss}
    t = t.assign(nivel=t["unique_id"].map(nivel), erro=(t["previsto"] - t["y"]).abs())
    g = t.groupby(["modelo", "ajuste", "nivel"], as_index=False).agg(erro=("erro", "sum"), real=("y", "sum"))
    g["erro"] = 100 * g["erro"] / g["real"]
    p = g.pivot(index=["modelo", "ajuste"], columns="nivel", values="erro").reset_index()
    p["media"] = p[list(tags)].mean(axis=1)
    return p.sort_values(["media", "modelo", "ajuste"]).reset_index(drop=True)


def buraco(t):
    """Quanto a soma dos estados se afasta da previsão do país."""
    b = t[t["ajuste"] == "sem ajuste"].assign(n=lambda x: x["unique_id"].str.count("/"))
    est = b[b["n"] == 2].groupby(["modelo", "corte", "ds"])["previsto"].sum()
    pais = b[b["n"] == 0].set_index(["modelo", "corte", "ds"])["previsto"]
    return (100 * (est - pais).abs() / pais).groupby("modelo").agg(["mean", "max"]).reset_index()


def tudo():
    y, S, tags = base()
    val = pd.concat([longo(prever(y, S, tags, pd.Timestamp(c))) for c in VALIDACAO])
    tes = pd.concat([longo(prever(y, S, tags, pd.Timestamp(c))) for c in TESTE])
    pv, pt = placar(val, tags), placar(tes, tags)
    coerentes = pv[pv["ajuste"] != "sem ajuste"]
    escolha = coerentes.iloc[0][["modelo", "ajuste"]].tolist()
    futuro = longo(prever(y, S, tags, y["ds"].max(), final=True))
    futuro = futuro[(futuro["modelo"] == escolha[0]) & (futuro["ajuste"] == escolha[1])]
    # faixa: erros relativos do método escolhido nos quatro períodos já conhecidos, por série
    e = pd.concat([val, tes])
    e = e[(e["modelo"] == escolha[0]) & (e["ajuste"] == escolha[1])]
    return dict(y=y, S=S, tags=tags, validacao=pv, teste=pt, escolha=escolha, futuro=futuro, erros=e, detalhe=tes, buraco=buraco(tes))


if __name__ == "__main__":
    r = tudo()
    SAIDA.mkdir(exist_ok=True)
    m, a = r["escolha"]
    esc = lambda t: t[(t["modelo"] == m) & (t["ajuste"] == a)]
    gravar = lambda t, n: t.round(4).to_csv(SAIDA / f"{n}.csv", sep=";", index=False)
    gravar(r["validacao"], "validacao"), gravar(r["teste"], "teste"), gravar(r["buraco"], "buraco")
    gravar(r["futuro"][["unique_id", "ds", "previsto"]].sort_values(["unique_id", "ds"]), "previsao")
    gravar(pd.concat([esc(r["detalhe"]), r["detalhe"][(r["detalhe"]["modelo"] == "MesmoMes") & (r["detalhe"]["ajuste"] == "sem ajuste")]])[["unique_id", "ds", "corte", "modelo", "ajuste", "previsto", "y"]].sort_values(["modelo", "unique_id", "ds"]), "testedetalhe")
    gravar(r["y"], "historico")
    (SAIDA / "escolha.csv").write_text(f"modelo;ajuste\n{m};{a}\n", encoding="utf-8")
    print("escolhido na validação:", r["escolha"]), print(r["validacao"].head(8).round(2)), print(r["teste"].round(2).to_string()), print(r["buraco"].round(2))
