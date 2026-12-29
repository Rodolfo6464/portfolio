"""Monta a rede: quem investe em quem, quanto, e o que cada fundo tem fora de outros fundos."""
from pathlib import Path

import polars as pl

AQUI = Path(__file__).parent
BRUTO, DADOS = AQUI / "dados" / "bruto", AQUI / "dados"
MES = "202606"
# estes itens são dívidas do fundo e entram com sinal negativo
PASSIVO = r"(?i)a pagar|passivas|lançadas|obrigaç|a entregar"
DIAS = {"junho": "2026-06-30", "julho": "2026-07-31", "antes": "2026-10-23", "depois": "2026-10-26"}


def ler(bloco):
    texto = (BRUTO / "cda" / f"cda_fi_{bloco}_{MES}.csv").read_text(encoding="cp1252", errors="replace")
    return pl.read_csv(texto.encode(), separator=";", infer_schema=False, quote_char=None, truncate_ragged_lines=True)


def montar():
    cnpj = lambda c: pl.col(c).str.replace_all(r"\D", "")
    valor = pl.col("VL_MERC_POS_FINAL").cast(pl.Float64).fill_null(0)
    fundos = ler("PL").select(fundo=cnpj("CNPJ_FUNDO_CLASSE"), nome=pl.col("DENOM_SOCIAL").str.strip_chars(), pl=pl.col("VL_PATRIM_LIQ").cast(pl.Float64)).unique("fundo", keep="first", maintain_order=True)
    ligacoes = (ler("BLC_2").select(origem=cnpj("CNPJ_FUNDO_CLASSE"), destino=cnpj("CNPJ_FUNDO_CLASSE_COTA"), nome=pl.col("NM_FUNDO_CLASSE_SUBCLASSE_COTA").str.strip_chars(), valor=valor)
                .filter((pl.col("valor") > 0) & (pl.col("destino").str.len_chars() == 14)).group_by("origem", "destino").agg(pl.col("nome").sort().first(), pl.col("valor").sum()))
    itens = pl.concat([ler(b).select(fundo=cnpj("CNPJ_FUNDO_CLASSE"), tipo="TP_APLIC", valor=valor, bloco=pl.lit(b)) for b in ["BLC_1", "BLC_2", "BLC_3", "BLC_4", "BLC_5", "BLC_6", "BLC_7", "BLC_8", "CONFID"]])
    itens = itens.with_columns(valor=pl.when(pl.col("tipo").str.contains(PASSIVO)).then(-pl.col("valor")).otherwise(pl.col("valor")))
    carteira = itens.group_by("fundo", "bloco", "tipo").agg(pl.col("valor").sum()).sort("fundo", "bloco", "tipo")
    # nós que aparecem só como destino (fundos fechados, imobiliários e outros fora desta base)
    fora = ligacoes.join(fundos, left_on="destino", right_on="fundo", how="anti").group_by("destino").agg(pl.col("nome").sort().first()).rename({"destino": "fundo"}).with_columns(pl=pl.lit(None, pl.Float64))
    nos = pl.concat([fundos, fora]).sort("fundo").with_row_index("no")
    ligacoes = ligacoes.drop("nome").sort("origem", "destino")
    d = pl.scan_csv(BRUTO / "inf_diario_fi_*.csv", separator=";", infer_schema=False).filter(pl.col("DT_COMPTC").is_in(list(DIAS.values())) & pl.col("ID_SUBCLASSE").is_null())
    d = (d.select(fundo=cnpj("CNPJ_FUNDO_CLASSE"), dia="DT_COMPTC", cota=pl.col("VL_QUOTA").cast(pl.Float64), cotistas=pl.col("NR_COTST").cast(pl.Int64)).filter(pl.col("cota") > 0).collect()
         .sort("fundo", "dia", "cota").unique(["fundo", "dia"], keep="last", maintain_order=True))
    cotas = d.pivot("dia", index="fundo", values="cota").select("fundo", **{k: pl.col(v) for k, v in DIAS.items()})
    pessoas = d.filter(pl.col("dia") == DIAS["junho"]).select("fundo", "cotistas")
    return nos.join(pessoas, on="fundo", how="left", maintain_order="left"), ligacoes, carteira, cotas.sort("fundo")


if __name__ == "__main__":
    for nome, t in zip(("nos", "ligacoes", "carteira", "cotas"), montar()):
        t.write_parquet(DADOS / f"{nome}.parquet", compression="zstd")
        print(nome, t.shape)
