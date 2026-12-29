"""Reproduz a noite: cada falta de luz vira um aviso que chega com atraso, fora de ordem, em arquivos de um minuto.

Os atrasos são hipotéticos: metade chega em até 2 minutos e 5% demoram de 20 a 60 minutos. Semente fixa.
"""
import json
import math
import os
import random
import shutil
from datetime import datetime, timedelta
from pathlib import Path

import duckdb

AQUI = Path(__file__).parent
DADOS, ENTRADA = AQUI / "dados", AQUI / "dados" / "entrada"
COMECO, FINAL = datetime(2025, 10, 13, 23, 50), datetime(2025, 10, 14, 2, 0)


def avisos(semente=14):
    sorteio = random.Random(semente)
    linhas = duckdb.execute(f"select id, distribuidora, conjunto, inicio, consumidores from '{(DADOS / 'noite.parquet').as_posix()}' order by id").fetchall()
    for i, dist, conj, inicio, cons in linhas:
        atraso = sorteio.uniform(20, 60) if sorteio.random() < 0.05 else math.exp(sorteio.gauss(math.log(2), 0.6))
        chegada = inicio + timedelta(minutes=atraso)
        if COMECO <= chegada < FINAL:
            yield chegada, {"id": i, "distribuidora": dist, "conjunto": conj, "inicio": inicio.isoformat(sep=" "), "consumidores": cons}


def gravar(semente=14, pasta=ENTRADA):
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir(parents=True)
    minutos = {}
    for chegada, a in avisos(semente):
        minutos.setdefault(chegada.replace(second=0, microsecond=0), []).append(a)
    t = COMECO
    while t < FINAL:      # um arquivo por minuto, mesmo vazio, para o relógio andar
        arquivo = pasta / f"{t:%Y%m%d%H%M}.json"
        arquivo.write_text("\n".join(json.dumps(a, ensure_ascii=False) for a in minutos.get(t, [])) + "\n", encoding="utf-8")
        os.utime(arquivo, (t.timestamp(), t.timestamp()))      # o Spark lê pela hora do arquivo: aqui ela é a hora da simulação
        t += timedelta(minutes=1)
    return sum(map(len, minutos.values()))


if __name__ == "__main__":
    print(gravar(), "avisos")
