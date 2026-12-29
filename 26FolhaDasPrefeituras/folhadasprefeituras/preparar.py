"""Transforma os relatórios fiscais do Siconfi nas tabelas do painel e separa os que têm erro evidente de preenchimento."""
import json
from calendar import monthrange
from datetime import date
from pathlib import Path
from statistics import median

import polars as pl

DADOS = Path(__file__).parent / "dados"
LIMITE = 54.0  # % da receita corrente líquida ajustada que o Executivo municipal pode gastar com pessoal
FIM = {"Q2": 8, "Q3": 12, "S1": 6, "S2": 12}
CONTAS = {"DespesaComPessoalTotal": "Pessoal", "ReceitaCorrenteLiquidaAjustada": "Ajustada", "ReceitaCorrenteLiquidaLimiteLegal": "Corrente"}
TOTAL12 = {"DespesaComPessoalBruta": "Bruta", "DespesaComPessoalNaoComputada": "NaoComputada", "DespesaComPessoalAtivoBruta": "Ativos", "DespesaComPessoalInativoEPensionistasBruta": "Inativos"}


def ler():
    linhas = []
    for arq in sorted((DADOS / "bruto").glob("24*_*.json")):
        ibge, ano, periodo = arq.stem.split("_")
        if int(ano) < 2018 or periodo == "Q1":  # antes disso faltam colunas e prefeituras; abril de 2026 é antigo demais
            continue
        r = {"IdMunicipio": int(ibge), "Ano": int(ano), "Periodo": periodo}
        for x in json.loads(arq.read_text(encoding="utf-8")):
            if (x["rotulo"] or "Padrão") != "Padrão" or not x["instituicao"].startswith("Prefeitura"):
                continue
            cod, col = x["cod_conta"], x["coluna"]
            if col == "Valor" and cod in CONTAS:
                r[CONTAS[cod]] = x["valor"]
            elif col.startswith("% sobre a RCL") and cod == "DespesaComPessoalTotal":
                r["Informado"] = x["valor"]
            elif cod in TOTAL12 and (col.upper().startswith("TOTAL") or "RESTOS" in col.upper()):
                r[TOTAL12[cod]] = r.get(TOTAL12[cod], 0) + (x["valor"] or 0)
            r["Populacao"] = x["populacao"]
        if r.get("Pessoal") and (r.get("Ajustada") or r.get("Corrente")):
            r["Receita"] = r.get("Ajustada") or r["Corrente"]
            linhas.append(r)
    return pl.DataFrame(linhas, infer_schema_length=None)


def marcar(t):
    """Erro evidente: receita a menos de 60% ou mais de 170% da mediana dos anos vizinhos com relatório válido, ou gasto fora da faixa de 15% a 100% da receita."""
    vizinho = []
    por = {k[0]: g.sort("Ano", "Mes").rows(named=True) for k, g in t.group_by("IdMunicipio")}
    for r in t.iter_rows(named=True):
        perto = [x["Receita"] for x in por[r["IdMunicipio"]] if abs(x["Ano"] - r["Ano"]) <= 2 and x["Ano"] != r["Ano"] and 0.15 < x["Pessoal"] / x["Receita"] < 1]
        vizinho.append(r["Receita"] / median(perto) if perto else 1.0)
    return t.with_columns(RazaoReceita=pl.Series(vizinho)).with_columns(Suspeito=(~pl.col("RazaoReceita").is_between(0.6, 1.7)) | (~(pl.col("Pessoal") / pl.col("Receita")).is_between(0.15, 1)))


def deflator():
    ipca = json.loads((DADOS / "ipca.json").read_text(encoding="utf-8"))
    nivel, i = {}, 1.0
    for x in ipca:
        d, m, a = x["data"].split("/")
        i *= 1 + float(x["valor"]) / 100
        nivel[int(a), int(m)] = i
    return {k: i / v for k, v in nivel.items()}, max(nivel)


def preparar():
    t = ler().with_columns(Mes=pl.col("Periodo").replace_strict(FIM))
    t = marcar(t)
    fator, ultimo = deflator()
    t = t.with_columns(Data=pl.Series([date(a, m, monthrange(a, m)[1]) for a, m in zip(t["Ano"], t["Mes"])]), FatorIPCA=pl.Series([fator[a, m] for a, m in zip(t["Ano"], t["Mes"])]))
    bom = t.filter(~pl.col("Suspeito")).sort("IdMunicipio", "Data").group_by("IdMunicipio", "Ano", maintain_order=True).last()
    mun = [m for m in json.loads((DADOS / "bruto" / "municipios.json").read_text(encoding="utf-8")) if str(m["id"]).startswith("24")]
    pop = dict(t.sort("Data").group_by("IdMunicipio").agg(pl.col("Populacao").last()).iter_rows())
    dm = pl.DataFrame([{"IdMunicipio": m["id"], "Municipio": m["nome"], "Mesorregiao": m["microrregiao"]["mesorregiao"]["nome"], "Microrregiao": m["microrregiao"]["nome"], "Populacao": pop.get(m["id"])} for m in mun])
    dm = dm.with_columns(Porte=pl.when(pl.col("Populacao") < 5000).then(pl.lit("1. Até 5 mil")).when(pl.col("Populacao") < 10000).then(pl.lit("2. De 5 a 10 mil")).when(pl.col("Populacao") < 50000).then(pl.lit("3. De 10 a 50 mil")).otherwise(pl.lit("4. Mais de 50 mil"))).sort("Municipio")
    f = bom.select("IdMunicipio", "Ano", "Data", "Pessoal", "Receita", "Bruta", "NaoComputada", "Ativos", "Inativos", "FatorIPCA").sort("Ano", "IdMunicipio")
    sus = t.filter(pl.col("Suspeito")).join(dm.select("IdMunicipio", "Municipio"), on="IdMunicipio").select("Municipio", "Ano", "Periodo", "Informado", "Pessoal", "Receita", "RazaoReceita").sort("Ano", "Municipio")
    return {"dMunicipio": dm, "fGestao": f, "suspeitos": sus}, t


if __name__ == "__main__":
    tab, t = preparar()
    for n, x in tab.items():
        x.write_csv(DADOS / f"{n}.csv", separator=";", float_precision=6)
        print(n, x.shape)
    print("relatórios lidos:", t.height)
