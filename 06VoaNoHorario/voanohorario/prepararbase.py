"""Consolida VRA/ANAC, valida e gera base leve para o Tableau.
Uso: python prepararbase.py <pasta_csv> <pasta_saida>"""
import sys, glob, os, re
import pandas as pd, numpy as np, airportsdata

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
COLS = ["cia", "voo", "di", "tipo_linha", "origem", "destino", "partida_prevista", "partida_real",
        "chegada_prevista", "chegada_real", "situacao", "justificativa"]
CIAS = {"TAM": "LATAM", "GLO": "Gol", "AZU": "Azul", "TAP": "TAP", "JES": "JetSMART", "ARG": "Aerolíneas Argentinas",
        "LAN": "LATAM Chile", "ACN": "Azul Conecta", "CMP": "Copa", "IBE": "Iberia", "AVA": "Avianca", "LPE": "LATAM Peru",
        "SKU": "Sky Airline", "AAL": "American", "JAT": "JetSMART Argentina", "DAL": "Delta", "UAL": "United",
        "AFR": "Air France", "KLM": "KLM", "DLH": "Lufthansa", "UAE": "Emirates", "PTB": "Voepass", "TTL": "Total",
        "MAP": "MAP", "FBZ": "Flybondi", "BOV": "BoA", "AEA": "Air Europa", "ITY": "ITA", "TPU": "Avianca Costa Rica",
        "SID": "Sideral", "ABJ": "Abaeté", "QTR": "Qatar", "THY": "Turkish", "ETH": "Ethiopian", "SWG": "Sunwing"}
log = []

def escrever_hyper(d, path):
    from tableauhyperapi import HyperProcess, Telemetry, Connection, CreateMode, TableDefinition, SqlType, Inserter, TableName, NOT_NULLABLE, NULLABLE
    tipos = {"data": SqlType.date(), "mes": SqlType.date(), "partida_prevista": SqlType.timestamp()}
    cols = []
    for c in d.columns:
        if c in tipos: t = tipos[c]
        elif d[c].dtype.kind in "iu": t = SqlType.big_int()
        elif d[c].dtype.kind == "f": t = SqlType.double()
        else: t = SqlType.text()
        cols.append(TableDefinition.Column(c, t, NULLABLE))
    tdef = TableDefinition(TableName("Extract", "Extract"), cols)
    x = d.copy()
    for c in ("data", "mes"): x[c] = x[c].dt.date
    x["partida_prevista"] = x.partida_prevista.dt.to_pydatetime()
    rows = x.astype(object).where(x.notna(), None).values.tolist()
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        with Connection(hp.endpoint, path, CreateMode.CREATE_AND_REPLACE) as cn:
            cn.catalog.create_schema("Extract"); cn.catalog.create_table(tdef)
            with Inserter(cn, tdef) as ins:
                ins.add_rows(rows); ins.execute()

arqs = sorted(glob.glob(os.path.join(SRC, "*VRA*.csv")))
partes = []
for f in arqs:
    m = re.search(r"VRA_?(\d{4})(\d{1,2})\.csv$", f)
    t = pd.read_csv(f, sep=";", skiprows=1, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    t.columns = COLS
    t["arquivo"] = f"{m.group(1)}-{int(m.group(2)):02d}"
    partes.append(t)
df = pd.concat(partes, ignore_index=True)
log.append(("Linhas lidas", len(df)))

n0 = len(df); df = df.drop_duplicates(subset=COLS); log.append(("Duplicadas exatas removidas", n0 - len(df)))
for c in ["partida_prevista", "partida_real", "chegada_prevista", "chegada_real"]:
    df[c] = pd.to_datetime(df[c].str[:19], format="%Y-%m-%d %H:%M:%S", errors="coerce")

n0 = len(df); df = df[(df.di == "0") & df.tipo_linha.isin(["N", "I"])]
log.append(("Fora do escopo (DI <> 0 ou linha cargueira)", n0 - len(df)))
n0 = len(df); df = df[df.partida_prevista.notna()]
log.append(("Sem partida prevista", n0 - len(df)))
df["mes"] = df.partida_prevista.dt.to_period("M").dt.to_timestamp()
n0 = len(df); df = df[df.mes.dt.strftime("%Y-%m").isin(df.arquivo.unique())]
log.append(("Partida prevista fora dos meses carregados", n0 - len(df)))

df["realizado"] = (df.situacao == "REALIZADO").astype(int)
df["cancelado"] = (df.situacao == "CANCELADO").astype(int)
df["atraso_min"] = (df.partida_real - df.partida_prevista).dt.total_seconds() / 60
inval = (df.realizado == 1) & (df.atraso_min.isna() | (df.atraso_min < -120) | (df.atraso_min > 1440))
log.append(("Atraso inválido (sem horário real, < -120 ou > 1440 min): fora do cálculo de atraso", int(inval.sum())))
df.loc[inval | (df.realizado == 0), "atraso_min"] = np.nan
df["valido_atraso"] = df.atraso_min.notna().astype(int)
df["atraso_30"] = (df.atraso_min > 30).astype(int)
df["atraso_60"] = (df.atraso_min > 60).astype(int)

ap = airportsdata.load("ICAO")
def g(code, k):
    return ap.get(code, {}).get(k)
for lado, col in (("orig", "origem"), ("dest", "destino")):
    cod = df[col].unique()
    dim = pd.DataFrame({col: cod, f"{lado}_iata": [g(c, "iata") or c for c in cod], f"{lado}_cidade": [g(c, "city") for c in cod],
                        f"{lado}_uf": [g(c, "subd") for c in cod], f"{lado}_pais": [g(c, "country") for c in cod],
                        f"{lado}_lat": [g(c, "lat") for c in cod], f"{lado}_lon": [g(c, "lon") for c in cod]})
    df = df.merge(dim, on=col, how="left")
sem = df.orig_lat.isna() | df.dest_lat.isna()
log.append(("Aeroporto sem coordenada (fica fora só do mapa)", int(sem.sum())))
df["companhia"] = df.cia.map(CIAS).fillna(df.cia)
df["rota"] = df.orig_iata + "-" + df.dest_iata
df["hora_prevista"] = df.partida_prevista.dt.hour
df["dia_semana_n"] = df.partida_prevista.dt.dayofweek + 1
df["dia_semana"] = df.dia_semana_n.map({1: "Seg", 2: "Ter", 3: "Qua", 4: "Qui", 5: "Sex", 6: "Sáb", 7: "Dom"})
df["data"] = df.partida_prevista.dt.normalize()
df["linha"] = df.tipo_linha.map({"N": "Doméstica", "I": "Internacional"})

base = df[["data", "mes", "partida_prevista", "hora_prevista", "dia_semana_n", "dia_semana", "cia", "companhia", "voo", "linha",
           "origem", "orig_iata", "orig_cidade", "orig_uf", "orig_pais", "orig_lat", "orig_lon",
           "destino", "dest_iata", "dest_cidade", "dest_uf", "dest_pais", "dest_lat", "dest_lon", "rota",
           "realizado", "cancelado", "valido_atraso", "atraso_min", "atraso_30", "atraso_60"]].copy()
log.append(("Voos na base final", len(base)))

# conciliação mensal (mesma regra que o painel calcula), para comparar com o indicador publicado pela ANAC
con = base.groupby("mes").agg(voos_previstos=("voo", "size"), realizados=("realizado", "sum"), cancelados=("cancelado", "sum"),
                              com_atraso_valido=("valido_atraso", "sum"), atraso_30=("atraso_30", "sum"), atraso_60=("atraso_60", "sum"),
                              atraso_mediano_min=("atraso_min", "median")).reset_index()
con["pct_cancelado"] = con.cancelados / con.voos_previstos
con["pct_atraso_30"] = con.atraso_30 / con.com_atraso_valido
con["pct_atraso_60"] = con.atraso_60 / con.com_atraso_valido
con["anac_pct_atraso_30"] = np.nan; con["anac_pct_cancelado"] = np.nan
con["mes"] = con.mes.dt.strftime("%Y-%m")

base.to_pickle(f"{OUT}/voos.pkl")
escrever_hyper(base, f"{OUT}/voos.hyper")
con.rename(columns=lambda c: c.replace("_", " ")).to_csv(f"{OUT}/conciliacaomensal.csv", index=False, sep=";", decimal=",")
pd.DataFrame(log, columns=["etapa", "linhas"]).to_csv(f"{OUT}/logqualidade.csv", index=False, sep=";")
for k, v in log: print(f"{k}: {v:,}")
print(con[["mes", "voos_previstos", "pct_cancelado", "pct_atraso_30", "pct_atraso_60", "atraso_mediano_min"]].round(4).to_string(index=False))
