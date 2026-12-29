"""Resume os dados de meia em meia hora do ONS em três tabelas pequenas, com Polars."""
from pathlib import Path

import polars as pl

AQUI = Path(__file__).parent
BRUTO, DADOS = AQUI / "dados" / "bruto", AQUI / "dados"
FIM = "2026-12-27"  # último dia completo publicado quando o projeto foi feito


def meia_hora():
    """RN, uma linha por usina e meia hora. O corte vale zero quando não houve restrição."""
    t = pl.concat([pl.scan_parquet(p) for p in sorted(BRUTO.glob("restricao*.parquet"))], how="diagonal_relaxed")
    cmo = (pl.concat([pl.scan_parquet(p) for p in sorted(BRUTO.glob("cmo*.parquet"))], how="vertical_relaxed")
           .filter(pl.col("id_subsistema").str.strip_chars() == "NE")
           .select(pl.col("din_instante").cast(pl.Datetime("us")), cmo=pl.col("val_cmo").cast(pl.Float64)).unique("din_instante"))
    return (t.filter((pl.col("id_estado") == "RN") & (pl.col("din_instante").dt.date() <= pl.lit(FIM).str.to_date()))
            .select(pl.col("din_instante").cast(pl.Datetime("us")), usina=pl.col("nom_usina").str.strip_chars(), ponto=pl.col("nom_pontoconexao").str.strip_chars(),
                    # MWmed em meia hora vira MWh ao dividir por 2
                    gerado=pl.col("val_geracao") / 2, referencia=pl.col("val_geracaoreferencia") / 2,
                    cortado=pl.col("val_geracaonaorealizadaapuradafinal").fill_null(0) / 2,
                    cortadobruto=pl.col("val_geracaonaorealizadaapurada").fill_null(0) / 2,
                    potencia="val_disponibilidade", razao=pl.col("cod_razaorestricao"), detalhe=pl.col("dsc_restricao"))
            .join(cmo, on="din_instante", how="left"))


def tabelas():
    m = meia_hora().collect()
    dia = pl.col("din_instante").dt.date()
    corte = lambda r: (pl.col("cortado").filter(pl.col("razao") == r).sum()).alias(r)
    diario = (m.group_by(dia=dia, usina="usina")
              .agg(pl.col("ponto").last(), pl.col("gerado", "cortado", "cortadobruto").sum(), pl.col("potencia").max(),
                   corte("ENE"), corte("CNF"), corte("REL"),
                   valor=(pl.col("cortado") * pl.max_horizontal(pl.col("cmo"), 0)).sum(), meiashoras=pl.len())
              .sort("dia", "usina"))
    horario = (m.group_by(ano=pl.col("din_instante").dt.year(), hora=pl.col("din_instante").dt.hour(), usina="usina")
               .agg(pl.col("gerado", "cortado").sum()).sort("ano", "hora", "usina"))
    motivo = (m.filter(pl.col("cortado") > 0)
              .group_by(ano=pl.col("din_instante").dt.year(), razao="razao", detalhe="detalhe")
              .agg(pl.col("cortado").sum()).sort("ano", "cortado", "razao", "detalhe", descending=[False, True, False, False]))
    return diario, horario, motivo


if __name__ == "__main__":
    for nome, t in zip(("diario", "horario", "motivo"), tabelas()):
        t.write_parquet(DADOS / f"{nome}.parquet", compression="zstd")
        print(nome, t.shape)
