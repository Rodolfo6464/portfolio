"""Funções do projeto: carga, métodos de previsão, teste no passado e métricas."""
import numpy as np
import pandas as pd
from scipy.stats import norm
from statsmodels.tsa.exponential_smoothing.ets import ETSModel
from statsmodels.tsa.statespace.sarimax import SARIMAX

MESES = {"JAN": 1, "FEV": 2, "MAR": 3, "ABR": 4, "MAI": 5, "JUN": 6,
         "JUL": 7, "AGO": 8, "SET": 9, "OUT": 10, "NOV": 11, "DEZ": 12}
H = 3


# ---------- carga ----------
def ler(caminho):
    """Lê um CSV da ANP: separador ';', decimal com vírgula, mês por extenso."""
    d = pd.read_csv(caminho, sep=";", encoding="utf-8-sig", dtype=str)
    d["VENDAS"] = d["VENDAS"].str.replace(",", ".", regex=False).astype(float)
    d["data"] = pd.to_datetime(dict(year=d["ANO"].astype(int), month=d["MÊS"].map(MESES), day=1))
    return d


def serie(vendas, uf=None, produto="ÓLEO DIESEL", regiao=None):
    """Série mensal (m³) de um produto para uma UF, uma região ou o Brasil (uf e regiao = None)."""
    d = vendas[vendas.PRODUTO == produto]
    if uf:
        d = d[d["UNIDADE DA FEDERAÇÃO"] == uf]
    if regiao:
        d = d[d["GRANDE REGIÃO"] == regiao]
    return d.groupby("data").VENDAS.sum().sort_index().asfreq("MS")


# ---------- métodos ----------
def _futuro(hist, h):
    return pd.date_range(hist.index[-1] + pd.offsets.MonthBegin(), periods=h, freq="MS")


def igual_ano_passado(hist, h=H):
    """Repete o mesmo mês do ano anterior."""
    return pd.Series([hist.iloc[-12 + i] for i in range(h)], index=_futuro(hist, h))


def media_3_meses(hist, h=H):
    """Média dos últimos 3 meses para todos os meses à frente."""
    return pd.Series(hist.iloc[-3:].mean(), index=_futuro(hist, h))


def ets(hist, h=H, intervalo=False):
    """Suavização exponencial: tendência amortecida e sazonalidade multiplicativa de 12 meses."""
    m = ETSModel(hist, error="add", trend="add", damped_trend=True,
                 seasonal="mul", seasonal_periods=12).fit(disp=False)
    if not intervalo:
        return m.forecast(h)
    p = m.get_prediction(start=len(hist), end=len(hist) + h - 1, rng=np.random.default_rng(42))   # intervalo por simulação: semente fixa
    f = pd.DataFrame({"previsao": p.predicted_mean})
    for nivel in (80, 95):
        q = p.summary_frame(alpha=1 - nivel / 100)
        f[f"inf_{nivel}"], f[f"sup_{nivel}"] = q["pi_lower"].values, q["pi_upper"].values
    return f


def sarima(hist, h=H):
    """SARIMA(0,1,1)(0,1,1)12, o modelo clássico de 'companhia aérea'."""
    return SARIMAX(hist, order=(0, 1, 1), seasonal_order=(0, 1, 1, 12)).fit(disp=False).forecast(h)


METODOS = {"Igual ao ano passado": igual_ano_passado, "Média 3 meses": media_3_meses,
           "ETS": ets, "SARIMA": sarima}


# ---------- teste no passado ----------
def teste_no_passado(s, inicio, metodos=METODOS, h=H, com_intervalo=True):
    """Origem móvel: em cada origem o método só recebe s[:origem] e prevê os h meses seguintes."""
    origens = s[inicio:].index[:-1]
    linhas = []
    for origem in origens:
        hist = s[:origem]
        reais = s[origem + pd.offsets.MonthBegin():].iloc[:h]
        for nome, f in metodos.items():
            prev = f(hist, h)
            for i, (d, real) in enumerate(reais.items(), start=1):
                linhas.append({"origem": origem, "mes": d, "h": i, "metodo": nome, "real": real, "previsto": prev[d]})
        if com_intervalo:
            fi = ets(hist, h, intervalo=True)
            for i, (d, real) in enumerate(reais.items(), start=1):
                linhas.append({"origem": origem, "mes": d, "h": i, "metodo": "ETS intervalo", "real": real,
                               "previsto": fi.loc[d, "previsao"], **fi.loc[d, ["inf_80", "sup_80", "inf_95", "sup_95"]].to_dict()})
    bt = pd.DataFrame(linhas)
    bt["erro"] = bt.previsto - bt.real
    return bt


# ---------- métricas ----------
def metricas(g):
    """MAE (m³), WAPE (%), viés (%) e RMSE (m³) de um conjunto com colunas real e previsto."""
    erro = g.previsto - g.real
    return pd.Series({"MAE (m³)": erro.abs().mean(),
                      "WAPE (%)": 100 * erro.abs().sum() / g.real.sum(),
                      "viés (%)": 100 * erro.sum() / g.real.sum(),
                      "RMSE (m³)": np.sqrt((erro ** 2).mean())})


def cobertura(iv):
    """% de meses em que o real caiu dentro dos intervalos de 80% e 95%."""
    return pd.Series({80: 100 * iv.real.between(iv.inf_80, iv.sup_80).mean(),
                      95: 100 * iv.real.between(iv.inf_95, iv.sup_95).mean()})


def estoque_seguranca(desvio_erro, nivel_servico, participacao=1.0):
    """Estoque de segurança = z(nível de serviço) x desvio do erro x participação de mercado."""
    return norm.ppf(nivel_servico) * desvio_erro * participacao
