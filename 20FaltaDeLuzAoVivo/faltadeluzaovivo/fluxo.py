"""Detector em Spark Structured Streaming. Lê um arquivo por vez, como se cada minuto chegasse na hora.

Para usar Kafka, só a leitura muda: spark.readStream.format("kafka") no lugar de format("json").
"""
import csv
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from regras import DADOS, PARTE, QUANTAS, SAIDA
from simular import COMECO, ENTRADA

ESPERA = "30 minutes"      # quanto a janela fica aberta para avisos atrasados


def rodar(entrada=ENTRADA, saida=SAIDA, trabalho=DADOS / "trabalho", espera=ESPERA):
    shutil.rmtree(trabalho, ignore_errors=True)
    spark = (SparkSession.builder.master("local[2]").appName("faltadeluz").config("spark.sql.shuffle.partitions", 2).config("spark.ui.enabled", "false").config("spark.sql.streaming.numRecentProgressUpdates", 1000)
             .config("spark.sql.session.timeZone", "America/Sao_Paulo").config("spark.driver.bindAddress", "127.0.0.1").config("spark.driver.host", "127.0.0.1").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    base = spark.read.parquet(str(DADOS / "distribuidoras.parquet")).withColumnRenamed("consumidores", "total")
    avisos = (spark.readStream.format("json").schema("id long, distribuidora string, conjunto long, inicio timestamp, consumidores long")
              .option("maxFilesPerTrigger", 1).load(str(entrada)))
    janelas = (avisos.withWatermark("inicio", espera).groupBy(F.window("inicio", "5 minutes").alias("w"), "distribuidora")
               .agg(F.sum("consumidores").alias("atingidos"), F.count("*").alias("avisos")))
    # joga fora o que passa do limite antes de sair do Spark
    alertas = (janelas.join(F.broadcast(base), "distribuidora").withColumn("parte", F.col("atingidos") / F.col("total"))
               .select(F.date_format("w.start", "yyyy-MM-dd HH:mm").alias("janela"), "distribuidora", "atingidos", "avisos", "parte"))
    visto, nacional, estado, lotes = {}, {}, {}, []

    def receber(lote, numero):
        lotes.append(numero)
        relogio = COMECO + timedelta(minutes=numero + 1)       # o arquivo do minuto fecha no minuto seguinte
        for r in lote.collect():
            estado[r.janela, r.distribuidora] = (r.atingidos, r.avisos)
            if r.parte >= PARTE and (r.janela, r.distribuidora) not in visto:
                visto[r.janela, r.distribuidora] = (relogio, r.atingidos)
                n = sum(j == r.janela for j, _ in visto)
                if n >= QUANTAS and r.janela not in nacional:
                    nacional[r.janela] = relogio

    q = alertas.writeStream.outputMode("update").foreachBatch(receber).option("checkpointLocation", str(trabalho / "marcas")).trigger(availableNow=True).start()
    q.awaitTermination()
    assert len(lotes) >= len(list(Path(entrada).glob("*.json"))), "um lote juntou mais de um minuto"
    lidos = sum(p.numInputRows for p in q.recentProgress)
    descartados = lidos - sum(n for _, n in estado.values())      # o que entrou menos o que foi contado em alguma janela
    spark.stop()
    saida.mkdir(exist_ok=True, parents=True)
    with open(saida / "alertas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["janela", "distribuidora", "alerta", "atingidos no alerta", "atingidos no fim", "avisos"])
        w.writerows([j, d, f"{t:%Y-%m-%d %H:%M}", a, *estado[j, d]] for (j, d), (t, a) in sorted(visto.items(), key=lambda x: (x[1][0], x[0])))
    with open(saida / "nacional.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["janela", "alerta", "descartados por atraso"])
        w.writerows([j, f"{t:%Y-%m-%d %H:%M}", descartados] for j, t in nacional.items())
    return visto, nacional, estado, descartados


if __name__ == "__main__":
    ini = datetime.now()
    v, n, _, d = rodar()
    print(f"{len(v)} alertas locais, nacional: {({j: str(t) for j, t in n.items()})}, descartados por atraso: {d}, {(datetime.now() - ini).seconds} s")
    sys.exit(0)
