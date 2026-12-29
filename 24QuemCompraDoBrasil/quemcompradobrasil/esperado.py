"""Calcula em Polars os mesmos números das medidas DAX. Serve para conferir o painel na primeira abertura."""
from datetime import date
from pathlib import Path

import polars as pl

AQUI = Path(__file__).parent


def tabelas():
    ler = lambda n, **k: pl.read_csv(AQUI / "dados" / f"{n}.csv", separator=";", try_parse_dates=True, **k)
    return {"dUF": ler("dUF"), "dPais": ler("dPais"), "dProduto": ler("dProduto", schema_overrides={"IdCapitulo": pl.String}), "fMensal": ler("fMensal"), "fProduto": ler("fProduto", schema_overrides={"IdCapitulo": pl.String})}


def periodo(t, ano, ate_mes=11):
    return t.filter((pl.col("Data").dt.year() == ano) & (pl.col("Data").dt.month() <= ate_mes))


def concentracao(t, chave, sufixo):
    """Maior item de cada estado, a parte dele, o índice de concentração e quantos itens somam 80%."""
    g = t.group_by("UF", chave).agg(v=pl.col("FOB").sum()).filter(pl.col("v") > 0).sort(["UF", "v", chave], descending=[False, True, False])
    g = g.with_columns(p=pl.col("v") / pl.col("v").sum().over("UF"))
    g = g.with_columns(antes=pl.col("p").cum_sum().over("UF") - pl.col("p"))
    return g.group_by("UF", maintain_order=True).agg(pl.col(chave).first().alias("maior " + sufixo), (100 * pl.col("p").first()).alias("parte " + sufixo), (10000 * (pl.col("p") ** 2).sum()).alias("indice " + sufixo), (pl.col("antes") < 0.8).sum().alias("80% " + sufixo))


def tudo():
    t = tabelas()
    m = t["fMensal"].join(t["dPais"], on="IdPais")
    p = t["fProduto"].join(t["dPais"], on="IdPais").join(t["dProduto"].select("IdCapitulo", "Produto"), on="IdCapitulo").filter(pl.col("Data").dt.year() == 2026)
    a, b = periodo(m, 2026), periodo(m, 2025)
    par = p.with_columns(Par=pl.col("Produto") + " para " + pl.col("Pais"))
    eua = lambda x, n: x.filter(pl.col("Pais") == "Estados Unidos").group_by("UF").agg((pl.col("FOB").sum() / 1e6).alias(n))
    est = (a.group_by("UF").agg(milhoes=pl.col("FOB").sum() / 1e6).join(b.group_by("UF").agg(antes=pl.col("FOB").sum() / 1e6), on="UF", how="left")
           .join(concentracao(a, "Pais", "comprador"), on="UF").join(concentracao(b, "Pais", "antes").select("UF", "maior antes", "parte antes"), on="UF")
           .join(concentracao(p, "Produto", "produto").select("UF", "maior produto", "parte produto"), on="UF").join(concentracao(par, "Par", "par").select("UF", "maior par", "parte par"), on="UF")
           .join(eua(a, "eua 2026"), on="UF", how="left").join(eua(b, "eua 2025"), on="UF", how="left").join(t["dUF"], on="UF").sort("parte comprador", descending=True))
    brasil = concentracao(a.with_columns(UF=pl.lit("BR")), "Pais", "comprador").row(0, named=True)
    v = a["FOB"].sum() / 1e6
    vb = b["FOB"].sum() / 1e6
    sem = est.filter(pl.col("UF") != "ND")
    geral = pl.DataFrame({"medida": ["Exportação (US$ mi)", "Exportação um ano antes (US$ mi)", "Variação (%)", "Parte do maior comprador (%)", "Índice de concentração", "Compradores que somam 80%", "Estados com um comprador acima de 40%", "Perda com corte de 20% (US$ mi)"],
                          "valor": [v, vb, 100 * (v / vb - 1), brasil["parte comprador"], brasil["indice comprador"], float(brasil["80% comprador"]), float((sem["parte comprador"] > 40).sum()), 0.2 * v * brasil["parte comprador"] / 100]})
    anos = m.group_by(ano=pl.col("Data").dt.year()).agg(bi=pl.col("FOB").sum() / 1e9, china=pl.col("FOB").filter(pl.col("Pais") == "China").sum() / pl.col("FOB").sum() * 100, eua=pl.col("FOB").filter(pl.col("Pais") == "Estados Unidos").sum() / pl.col("FOB").sum() * 100).sort("ano")
    meses = m.group_by(mes="Data").agg(china=pl.col("FOB").filter(pl.col("Pais") == "China").sum() / 1e9, eua=pl.col("FOB").filter(pl.col("Pais") == "Estados Unidos").sum() / 1e9, total=pl.col("FOB").sum() / 1e9).sort("mes")
    rn = m.filter((pl.col("UF") == "RN") & (pl.col("Data").dt.month() <= 11)).group_by(ano=pl.col("Data").dt.year(), pais="Pais").agg(milhoes=pl.col("FOB").sum() / 1e6).sort(["ano", "milhoes", "pais"], descending=[False, True, False])
    rn = rn.with_columns(parte=100 * pl.col("milhoes") / pl.col("milhoes").sum().over("ano"))
    rnp = p.filter(pl.col("UF") == "RN").group_by("Pais", "Produto").agg(milhoes=pl.col("FOB").sum() / 1e6).sort(["milhoes", "Pais", "Produto"], descending=[True, False, False]).head(15)
    return {"esperado": geral, "estados": est, "anos": anos, "meses": meses, "potiguar": rn.group_by("ano", maintain_order=True).head(6), "potiguarproduto": rnp}


if __name__ == "__main__":
    for nome, t in tudo().items():
        t.write_csv(AQUI / "saida" / f"{nome}.csv", separator=";", float_precision=4)
        print(nome)
