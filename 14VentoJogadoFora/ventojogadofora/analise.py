"""Perguntas do projeto, respondidas com as tabelas de dados/."""
from pathlib import Path

import polars as pl

AQUI = Path(__file__).parent
DADOS, SAIDA = AQUI / "dados", AQUI / "saida"
GARGALO = "AÇU III /"  # linhas de 500 kV que saem da subestação Açu III


def ler(nome):
    return pl.read_parquet(DADOS / f"{nome}.parquet")


def perda():
    """Parte da energia possível que foi cortada."""
    return 100 * pl.col("cortado").sum() / (pl.col("gerado").sum() + pl.col("cortado").sum())


def por_ano(d):
    return (d.group_by(ano=pl.col("dia").dt.year())
            .agg(gerado=pl.col("gerado").sum() / 1e6, cortado=pl.col("cortado").sum() / 1e6, bruto=pl.col("cortadobruto").sum() / 1e6,
                 perda=perda(), energetica=pl.col("ENE").sum() / 1e6, rede=pl.col("CNF").sum() / 1e6, externa=pl.col("REL").sum() / 1e6,
                 valor=pl.col("valor").sum() / 1e6, dias=pl.col("dia").n_unique()).sort("ano"))


def por_mes(d):
    return (d.group_by(mes=pl.col("dia").dt.truncate("1mo"))
            .agg(gerado=pl.col("gerado").sum() / 1e3, cortado=pl.col("cortado").sum() / 1e3, perda=perda()).sort("mes"))


def por_usina(d, ano):
    return (d.filter(pl.col("dia").dt.year() == ano).group_by("usina")
            .agg(pl.col("ponto").last(), potencia=pl.col("potencia").max(), gerado=pl.col("gerado").sum() / 1e3,
                 cortado=pl.col("cortado").sum() / 1e3, perda=perda(),
                 energetica=100 * pl.col("ENE").sum() / pl.col("cortado").sum(), valor=pl.col("valor").sum() / 1e6, dias=pl.len())
            .sort("perda", descending=True))


def por_hora(h, ano):
    return h.filter(pl.col("ano") == ano).group_by("hora").agg(perda=perda(), cortado=pl.col("cortado").sum() / 1e3).sort("hora")


def por_motivo(m, ano):
    """Quanto do corte vem do limite nas linhas que saem da subestação Açu III."""
    m = m.filter(pl.col("ano") == ano)
    total = m["cortado"].sum()
    texto = pl.col("detalhe").fill_null("").str.to_uppercase()
    return (m.with_columns(grupo=pl.when(texto.str.contains(GARGALO, literal=True)).then(pl.lit("Linhas que saem de Açu III"))
                           .when(texto.str.contains("CONTROLE DE FREQU")).then(pl.lit("Sobra de energia no país"))
                           .when(texto == "").then(pl.lit("Sem detalhe")).otherwise(pl.lit("Outras restrições de rede")))
            .group_by("grupo").agg(cortado=pl.col("cortado").sum() / 1e3, parte=100 * pl.col("cortado").sum() / total)
            .sort("cortado", descending=True))


def tudo():
    d, h, m = ler("diario"), ler("horario"), ler("motivo")
    return {"porano": por_ano(d), "pormes": por_mes(d), "porusina2025": por_usina(d, 2025), "porusina2026": por_usina(d, 2026),
            "porhora2026": por_hora(h, 2026), "pormotivo2026": por_motivo(m, 2026)}


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    for nome, t in tudo().items():
        t.write_csv(SAIDA / f"{nome}.csv", separator=";", float_precision=4)
        print(nome, t, sep="\n")
