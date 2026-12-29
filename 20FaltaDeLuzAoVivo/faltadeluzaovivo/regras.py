"""As duas regras do detector e a escolha dos limites, feita só com 2024."""
from pathlib import Path

import duckdb

AQUI = Path(__file__).parent
DADOS, SAIDA = AQUI / "dados", AQUI / "saida"
PARTE = 0.02         # alerta na distribuidora: 2% dos consumidores perdem a luz em uma janela de 5 minutos
QUANTAS = 5          # alerta nacional: cinco distribuidoras em alerta na mesma janela


def janelas(ano, parte, quantas):
    return duckdb.execute(f"""select janela, count(*) as distribuidoras, sum(atingidos)::bigint as atingidos from '{(DADOS / 'janelas.parquet').as_posix()}'
                              where year(janela) = {ano} and atingidos >= {parte} * consumidores group by 1 having count(*) >= {quantas} order by 1""").fetchall()


def quadro():
    linhas = []
    for parte in (0.005, 0.01, 0.02, 0.03, 0.05):
        for quantas in (3, 5, 8):
            linhas.append((parte, quantas, len(janelas(2024, parte, quantas)), len(janelas(2025, parte, quantas))))
    return linhas


def locais(ano):
    return duckdb.execute(f"""select distribuidora, count(*) as alertas, max(atingidos)::bigint as maior from '{(DADOS / 'janelas.parquet').as_posix()}'
                              where year(janela) = {ano} and atingidos >= {PARTE} * consumidores group by 1 order by 2 desc, 1""").fetchall()


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    grava = lambda nome, cab, ls: (SAIDA / nome).write_text("\n".join([";".join(cab)] + [";".join(map(str, l)) for l in ls]) + "\n", encoding="utf-8")
    grava("limites.csv", ("parte", "distribuidoras", "alertas nacionais 2024", "alertas nacionais 2025"), quadro())
    grava("nacionais2025.csv", ("janela", "distribuidoras", "atingidos"), janelas(2025, PARTE, QUANTAS))
    grava("nacionais2024.csv", ("janela", "distribuidoras", "atingidos"), janelas(2024, PARTE, QUANTAS))
    grava("locais2025.csv", ("distribuidora", "alertas", "maior"), locais(2025))
    for l in quadro():
        print(l)
    print("2024:", janelas(2024, PARTE, QUANTAS)), print("2025:", janelas(2025, PARTE, QUANTAS))
    print(sum(l[1] for l in locais(2025)), "alertas locais em 2025")
