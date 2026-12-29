"""Painel: streamlit run app.py"""
import altair as alt
import polars as pl
import streamlit as st

import analise

st.set_page_config(page_title="O vento jogado fora", layout="wide")
br = lambda x, c=1: f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


@st.cache_data
def carregar():
    return analise.ler("diario").with_columns(ano=pl.col("dia").dt.year())


d = carregar()
st.title("O vento jogado fora")
st.caption("Energia eólica que as usinas do RN deixaram de gerar por ordem do operador. Fonte: ONS.")
a, b = st.columns(2)
ano = a.selectbox("Ano", sorted(d["ano"].unique(), reverse=True))
usinas = sorted(d.filter(pl.col("ano") == ano)["usina"].unique())
usina = b.selectbox("Usina ou conjunto", ["Todas"] + usinas)
f = d.filter(pl.col("ano") == ano)
if usina != "Todas":
    f = f.filter(pl.col("usina") == usina)
gerado, cortado = f["gerado"].sum(), f["cortado"].sum()
c = st.columns(4)
c[0].metric("Energia gerada", br(gerado / 1e3, 0) + " GWh")
c[1].metric("Energia cortada", br(cortado / 1e3, 0) + " GWh")
c[2].metric("Parte perdida", br(100 * cortado / (gerado + cortado)) + "%")
c[3].metric("Valor pelo custo marginal", "R$ " + br(f["valor"].sum() / 1e6) + " mi")
mes = f.group_by(mes=pl.col("dia").dt.truncate("1mo")).agg((pl.col("ENE", "CNF", "REL").sum() / 1e3)).sort("mes").with_columns(pl.col("mes").dt.strftime("%m/%Y"))
st.subheader("Corte por mês e motivo (GWh)")
motivos = {"ENE": "Sobra de energia", "CNF": "Limite da rede", "REL": "Falha externa"}
barras = mes.rename(motivos).unpivot(index="mes", variable_name="motivo", value_name="GWh").with_columns(texto=pl.col("GWh").map_elements(br, return_dtype=pl.String))
st.altair_chart(alt.Chart(barras).mark_bar().encode(
    x=alt.X("mes:N", sort=None, title=None),
    y=alt.Y("GWh:Q", axis=alt.Axis(labelExpr="replace(format(datum.value, ',.0f'), ',', '.')")),
    color=alt.Color("motivo:N", title=None, scale=alt.Scale(domain=list(motivos.values()), range=["#B8C2CC", "#7A1F2B", "#C98A93"]), legend=alt.Legend(orient="top")),
    tooltip=[alt.Tooltip("mes:N", title="mês"), alt.Tooltip("motivo:N"), alt.Tooltip("texto:N", title="GWh")]), width="stretch")
st.subheader("Usinas do ano, da maior para a menor perda")
st.dataframe(analise.por_usina(d.drop("ano"), ano).select("usina", "ponto", pl.col("perda", "gerado", "cortado", "valor").round(1))
             .rename({"ponto": "ponto de conexão", "perda": "perda (%)", "gerado": "gerado (GWh)", "cortado": "cortado (GWh)", "valor": "valor (R$ mi)"}), hide_index=True,
             column_config={k: st.column_config.NumberColumn(format="localized") for k in ("perda (%)", "gerado (GWh)", "cortado (GWh)", "valor (R$ mi)")})
