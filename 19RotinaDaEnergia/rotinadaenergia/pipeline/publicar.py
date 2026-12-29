"""Grava o boletim e as tabelas em saida/. Só é chamado se todos os testes do dbt passarem."""
import argparse
import json
from datetime import date

import duckdb

from comum import BANCO, SAIDA

NOMES = {"eolica": "vento", "solar": "sol", "hidraulica": "água", "termica": "térmicas", "carga": "consumo", "exportacao": "energia enviada a outras regiões"}


def br(x, c=0):
    return f"{x:,.{c}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def frase(linhas):
    por = {r["fonte"]: r for r in linhas}
    dia = linhas[0]["dia"]
    cobertura = 100 * (por["eolica"]["gwh"] + por["solar"]["gwh"]) / por["carga"]["gwh"]
    maior = max((por[k] for k in ("eolica", "solar", "hidraulica", "termica")), key=lambda r: abs(r["gwh"] - r["referencia"]))
    sentido = "a mais" if maior["gwh"] > maior["referencia"] else "a menos"
    return (f"Em {dia:%d/%m/%Y}, vento e sol geraram o equivalente a {br(cobertura)}% do consumo do Nordeste. "
            f"A maior mudança foi em {NOMES[maior['fonte']]}: {br(abs(maior['gwh'] - maior['referencia']))} GWh {sentido} que a média dos mesmos dias da semana nas quatro semanas anteriores ({br(maior['variacao'], 0)}%).")


def publicar(dia, banco=BANCO, saida=SAIDA):
    con = duckdb.connect(str(banco), read_only=True)
    cur = con.execute("select * from analise.boletim order by fonte")
    linhas = [dict(zip([c[0] for c in cur.description], r)) for r in cur.fetchall()]
    saida.mkdir(parents=True, exist_ok=True)
    corrigidos = con.execute("select count(*) from bruto.cargas where versao > 1 and carregadoem = ?", [dia]).fetchone()[0]
    quarentena = [str(d[0]) for d in con.execute("select dia from analise.qualidade where situacao <> 'ok' order by dia").fetchall()]
    b = {"publicado em": str(dia), "dia": str(linhas[0]["dia"]), "resumo": frase(linhas), "dias corrigidos pelo ONS hoje": corrigidos, "dias em quarentena": len(quarentena),
         "fontes": [{"fonte": NOMES[r["fonte"]], "GWh": round(r["gwh"], 1), "media": round(r["referencia"], 1), "variacao": round(r["variacao"], 1)} for r in linhas]}
    parcial = saida / "boletim.parcial"
    parcial.write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")
    parcial.replace(saida / "boletim.json")
    for t in ("mensal", "qualidade", "diario"):
        con.execute(f"copy (from analise.{t} order by all) to '{(saida / (t + '.csv')).as_posix()}' (header, delimiter ';')")
    con.close()
    return b


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dia", type=date.fromisoformat, default=date.today())
    print(publicar(p.parse_args().dia)["resumo"])
