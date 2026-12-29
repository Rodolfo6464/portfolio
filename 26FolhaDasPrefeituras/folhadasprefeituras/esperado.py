"""Calcula em Polars os mesmos números das medidas DAX. Serve para conferir o painel na primeira abertura."""
from pathlib import Path

import polars as pl

AQUI = Path(__file__).parent
LIMITE, PRUDENTE, ALERTA = 0.54, 0.513, 0.486


def tabelas():
    ler = lambda n: pl.read_csv(AQUI / "dados" / f"{n}.csv", separator=";", try_parse_dates=True)
    return {"dMunicipio": ler("dMunicipio"), "fGestao": ler("fGestao")}


def situacao(p):
    return pl.when(p > LIMITE).then(pl.lit("Acima do limite")).when(p > PRUDENTE).then(pl.lit("Prudencial")).when(p > ALERTA).then(pl.lit("Alerta")).otherwise(pl.lit("Abaixo do alerta"))


def tudo():
    t = tabelas()
    f = t["fGestao"].join(t["dMunicipio"], on="IdMunicipio").with_columns(p=pl.col("Pessoal") / pl.col("Receita")).with_columns(situacao=situacao(pl.col("p")), excesso=(pl.col("Pessoal") - LIMITE * pl.col("Receita")).clip(lower_bound=0) / 1e6)
    a = f.filter(pl.col("Ano") == 2026)
    passa = lambda r: float((a["p"] * (1 + r) > LIMITE).sum())
    geral = pl.DataFrame({"medida": ["Prefeituras", "Gasto com pessoal (%)", "Mediana (%)", "Acima do limite", "Entre o prudencial e o limite", "Entre o alerta e o prudencial", "Acima do limite (R$ mi)", "Passariam do limite com reajuste de 5%"],
                          "valor": [float(a.height), 100 * a["Pessoal"].sum() / a["Receita"].sum(), 100 * a["p"].median(), float((a["situacao"] == "Acima do limite").sum()), float((a["situacao"] == "Prudencial").sum()), float((a["situacao"] == "Alerta").sum()), a["excesso"].sum(), passa(0.05)]})
    anos = f.group_by("Ano").agg(prefeituras=pl.len(), mediana=100 * pl.col("p").median(), bruta=100 * (pl.col("Bruta") / pl.col("Receita")).median(), acima=(pl.col("situacao") == "Acima do limite").sum(), prudencial=(pl.col("situacao") == "Prudencial").sum(), alerta=(pl.col("situacao") == "Alerta").sum()).sort("Ano")
    # mesmas prefeituras em todos os anos, em preços de novembro de 2026
    sempre = f.filter(pl.col("Ano") <= 2025).group_by("IdMunicipio").len().filter(pl.col("len") == 8)["IdMunicipio"]
    real = (f.filter(pl.col("IdMunicipio").is_in(sempre.to_list()) & (pl.col("Ano") <= 2025)).group_by("Ano").agg(n=pl.len(), pessoal=(pl.col("Pessoal") * pl.col("FatorIPCA")).sum() / 1e9, receita=(pl.col("Receita") * pl.col("FatorIPCA")).sum() / 1e9, fora=(pl.col("NaoComputada") * pl.col("FatorIPCA")).sum() / 1e9).sort("Ano"))
    real = real.with_columns(ipessoal=100 * pl.col("pessoal") / pl.col("pessoal").first(), ireceita=100 * pl.col("receita") / pl.col("receita").first())
    ant = f.filter(pl.col("Ano") == 2025).select("IdMunicipio", antes=100 * pl.col("p"))
    anosacima = f.filter(pl.col("Ano") <= 2025).group_by("IdMunicipio").agg(vezes=(pl.col("situacao") == "Acima do limite").sum())
    mun = (a.join(ant, on="IdMunicipio", how="left").join(anosacima, on="IdMunicipio", how="left").select("Municipio", "Mesorregiao", "Populacao", "Data", percentual=100 * pl.col("p"), antes="antes", situacao="situacao", excesso="excesso", vezes="vezes").sort("percentual", descending=True))
    porte = a.group_by("Porte").agg(prefeituras=pl.len(), mediana=100 * pl.col("p").median(), acima=(pl.col("situacao") == "Acima do limite").sum()).sort("Porte")
    sim = pl.DataFrame([{"reajuste": r, "acima": int(passa(r / 100))} for r in range(0, 21)])
    return {"esperado": geral, "anos": anos, "real": real, "municipios": mun, "porte": porte, "simulacao": sim}


if __name__ == "__main__":
    for nome, t in tudo().items():
        t.write_csv(AQUI / "saida" / f"{nome}.csv", separator=";", float_precision=4)
        print(nome, t if t.height < 30 else t.head(14), sep="\n")
