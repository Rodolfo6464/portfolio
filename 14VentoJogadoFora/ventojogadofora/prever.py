"""Prevê quanto cada usina vai perder no dia seguinte, com teste mês a mês em 2026.

Só usa o que se sabia até o fim da véspera. Os dados do ONS não trazem previsão de vento, então ela fica de fora.
"""
import lightgbm as lgb
import numpy as np
import polars as pl

from analise import DADOS, SAIDA

ALVO = "cortado"
PARAMS = dict(objective="regression_l1", learning_rate=0.04, num_leaves=31, min_data_in_leaf=200, feature_fraction=0.8,
              bagging_fraction=0.8, bagging_freq=1, seed=7, deterministic=True, force_row_wise=True, num_threads=2, verbose=-1)
VARIAVEIS = ["corte1", "corte2", "corte7", "media7", "media28", "possivel1", "possivel7", "perda1", "perda7", "energetica7", "rede7",
             "estado1", "estado7", "estadoperda1", "potencia", "semana", "mes", "ponto1"]


def base():
    d = pl.read_parquet(DADOS / "diario.parquet").with_columns(possivel=pl.col("gerado") + pl.col("cortado"))
    estado = d.group_by("dia").agg(estado=pl.col("cortado").sum(), estadopossivel=pl.col("possivel").sum()).sort("dia")
    estado = estado.with_columns(estado1=pl.col("estado").shift(1), estado7=pl.col("estado").shift(1).rolling_mean(7),
                                 estadoperda1=(pl.col("estado") / pl.col("estadopossivel")).shift(1))
    ponto = (d.group_by("ponto", "dia").agg(p=pl.col("cortado").sum()).sort("ponto", "dia")
             .with_columns(ponto1=pl.col("p").shift(1).over("ponto")).drop("p"))
    u = lambda e: e.over("usina")
    c, p = pl.col("cortado"), pl.col("possivel")
    d = d.sort("usina", "dia").with_columns(
        corte1=u(c.shift(1)), corte2=u(c.shift(2)), corte7=u(c.shift(7)), media7=u(c.shift(1).rolling_mean(7)), media28=u(c.shift(1).rolling_mean(28)),
        possivel1=u(p.shift(1)), possivel7=u(p.shift(1).rolling_mean(7)), perda1=u((c / p).shift(1)),
        perda7=u(c.shift(1).rolling_sum(7) / p.shift(1).rolling_sum(7)), energetica7=u(pl.col("ENE").shift(1).rolling_mean(7)),
        rede7=u(pl.col("CNF").shift(1).rolling_mean(7)), potencia=u(pl.col("potencia").shift(1)),
        semana=pl.col("dia").dt.weekday(), mes=pl.col("dia").dt.month(), intervalo=u(pl.col("dia").diff().dt.total_days()))
    return (d.join(estado.drop("estado", "estadopossivel"), on="dia").join(ponto, on=["ponto", "dia"])
            .filter(pl.col("media28").is_not_null() & (pl.col("intervalo") == 1)).sort("dia", "usina"))


def testar(b, ano=2026, rodadas=400):
    """Em cada mês, treina com os dias anteriores ao mês e prevê o mês. Dentro do mês, as defasagens usam a véspera real."""
    partes = []
    for mes in sorted(b.filter(pl.col("dia").dt.year() == ano)["dia"].dt.month().unique()):
        inicio = pl.date(ano, mes, 1)
        treino = b.filter((pl.col("dia") < inicio) & (pl.col("dia") >= pl.date(2023, 6, 1)))
        teste = b.filter((pl.col("dia").dt.year() == ano) & (pl.col("dia").dt.month() == mes))
        m = lgb.train(PARAMS, lgb.Dataset(treino.select(VARIAVEIS).to_numpy(), treino[ALVO].to_numpy()), rodadas)
        partes.append(teste.with_columns(modelo=pl.Series(np.maximum(m.predict(teste.select(VARIAVEIS).to_numpy()), 0))))
    return pl.concat(partes), m


def placar(t):
    linhas = []
    for nome, coluna in (("Igual a ontem", "corte1"), ("Média de 7 dias", "media7"), ("Média de 28 dias", "media28"), ("LightGBM", "modelo")):
        e = t.group_by("dia").agg(pl.col(coluna).sum(), pl.col(ALVO).sum())
        linhas.append({"metodo": nome, "erro por usina (MWh por dia)": (t[coluna] - t[ALVO]).abs().mean(),
                       "erro sobre o corte (%)": 100 * (t[coluna] - t[ALVO]).abs().sum() / t[ALVO].sum(),
                       "erro no total do RN (GWh por dia)": (e[coluna] - e[ALVO]).abs().mean() / 1e3,
                       "vies (%)": 100 * (t[coluna].sum() / t[ALVO].sum() - 1)})
    return pl.DataFrame(linhas)


if __name__ == "__main__":
    b = base()
    v, _ = testar(b, 2025)
    t, m = testar(b, 2026)
    SAIDA.mkdir(exist_ok=True)
    placar(v).write_csv(SAIDA / "placar2025.csv", separator=";", float_precision=3)
    placar(t).write_csv(SAIDA / "placar2026.csv", separator=";", float_precision=3)
    (t.group_by("dia").agg(pl.col("cortado", "modelo", "corte1").sum() / 1e3).sort("dia")
     .write_csv(SAIDA / "previsaodiaria.csv", separator=";", float_precision=3))
    (pl.DataFrame({"variavel": VARIAVEIS, "ganho": m.feature_importance("gain")}).sort("ganho", descending=True)
     .write_csv(SAIDA / "importancia.csv", separator=";", float_precision=1))
    print(placar(v), placar(t), sep="\n")
