"""Calcula em Polars os mesmos números das medidas DAX. Serve para conferir o painel na primeira abertura."""
from pathlib import Path

import polars as pl

AQUI = Path(__file__).parent


def tabelas():
    ler = lambda n, **k: pl.read_csv(AQUI / "dados" / f"{n}.csv", separator=";", try_parse_dates=True, **k)
    return ler("dFundo", schema_overrides={"CNPJ": pl.String}), ler("fMensal"), ler("fCDI")


def por_fundo(f, m, ate=None):
    m = m if ate is None else m.filter(pl.col("Data") <= ate)
    return (m.group_by("IdFundo").agg(fator=pl.col("Fator").product(), cdi=pl.col("FatorCDI").product())
            .join(f, on="IdFundo").with_columns(acima=pl.col("fator") > pl.col("cdi"), diferenca=pl.col("fator") / pl.col("cdi") - 1).sort("IdFundo"))


def resumo(p, chave):
    return (p.group_by(chave).agg(fundos=pl.len(), acima=100 * pl.col("acima").mean(), retorno=100 * (pl.col("fator").median() - 1),
                                  diferenca=100 * pl.col("diferenca").median(), patrimonio=pl.col("PatrimonioInicial").sum() / 1e9).sort(chave))


def tudo():
    f, m, c = tabelas()
    p = por_fundo(f, m)
    meses = m["Data"].dt.truncate("1mo").unique().sort()
    linha = []
    for mes in meses:
        fim = m.filter(pl.col("Data").dt.truncate("1mo") <= mes)["Data"].max()
        x = por_fundo(f, m, fim)
        linha.append({"mes": mes, "retorno": 100 * (x["fator"].median() - 1), "cdi": 100 * (c.filter(pl.col("Data") <= fim)["Fator"].product() - 1), "acima": 100 * x["acima"].mean()})
    fluxo = (m.join(f, on="IdFundo").group_by(mes=pl.col("Data").dt.truncate("1mo"), categoria="Categoria")
             .agg(liquida=(pl.col("Captacao") - pl.col("Resgate")).sum() / 1e9).sort("mes", "categoria"))
    final = m.filter(pl.col("Data") == m["Data"].max())["Patrimonio"].sum() / 1e12
    geral = pl.DataFrame({"medida": ["Fundos", "Fundos acima do CDI (%)", "Retorno mediano (%)", "CDI no período (%)", "Diferença mediana para o CDI (%)", "Patrimônio no fim (R$ trilhões)", "Captação líquida (R$ bilhões)"],
                          "valor": [float(p.height), 100 * p["acima"].mean(), 100 * (p["fator"].median() - 1), 100 * (c["Fator"].product() - 1), 100 * p["diferenca"].median(), final, fluxo["liquida"].sum()]})
    return {"esperado": geral, "categoria": resumo(p, "Categoria"), "situacao": resumo(p, "Situacao"), "taxa": resumo(p, "FaixaTaxa"),
            "taxarendafixa": resumo(p.filter(pl.col("Categoria") == "Renda fixa"), "FaixaTaxa"), "mes": pl.DataFrame(linha), "fluxo": fluxo,
            "fundos": p.select("Fundo", "CNPJ", "Categoria", "Anbima", "TaxaAdm", "Situacao", "PatrimonioInicial", retorno=100 * (pl.col("fator") - 1), diferenca=100 * pl.col("diferenca")).sort("diferenca", descending=True)}


if __name__ == "__main__":
    for nome, t in tudo().items():
        t.write_csv(AQUI / "saida" / f"{nome}.csv", separator=";", float_precision=4)
        if t.height < 30:
            print(nome, t, sep="\n")
