"""Roda as três camadas. Uso: python rodar.py PASTA_DOS_ZIPS PASTA_DE_TRABALHO"""
import glob, os, re, shutil, subprocess, sys, time
import camadas as k
from pyspark.sql import functions as F

ZIPS, LAGO = sys.argv[1], sys.argv[2]
SAIDA = sys.argv[3] if len(sys.argv) > 3 else "saida"
tempos = []

def cronometro(nome, ini, linhas=None):
    tempos.append((nome, round(time.time() - ini, 1), linhas)); print(tempos[-1], flush=True)

def bronze(spark, tabela, padrao):
    ini = time.time(); total = 0
    for z in sorted(glob.glob(f"{ZIPS}/{padrao}")):
        destino = f"{LAGO}/bronze/{tabela}/parte={re.search(r'(\d?)\.zip', z).group(1) or 0}"
        if not os.path.exists(destino + "/_SUCCESS"):
            os.makedirs(f"{LAGO}/tmp", exist_ok=True); csv = f"{LAGO}/tmp/a.csv"
            with open(csv, "wb") as o: subprocess.run(["unzip", "-p", z], stdout=o, check=True)
            n = int(subprocess.run(["wc", "-l", csv], capture_output=True, text=True).stdout.split()[0])
            k.ler(spark, tabela, csv).write.mode("overwrite").option("compression", "zstd").parquet(destino); os.remove(csv)
            m = spark.read.parquet(destino).count(); assert m == n, f"{z}: {n} linhas no arquivo e {m} no bronze"
        total += spark.read.parquet(destino).count(); print(tabela, destino[-1], total, flush=True)
    cronometro(f"bronze {tabela}", ini, total)

def salvar(d, nome): d.toPandas().to_csv(f"{SAIDA}/{nome}.csv", sep=";", index=False)

def prata(spark):
    ini = time.time(); mun = spark.read.option("sep", ";").option("encoding", "ISO-8859-1").csv(f"{LAGO}/municipios.csv").toDF("codigo", "nome")
    d = k.problemas(spark.read.parquet(f"{LAGO}/bronze/estabelecimentos").drop("parte"), mun)
    d.write.mode("overwrite").option("compression", "zstd").partitionBy("problema").parquet(f"{LAGO}/avaliado")
    a = spark.read.parquet(f"{LAGO}/avaliado")
    salvar(a.groupBy(F.coalesce("problema", F.lit("passou")).alias("resultado")).count().orderBy(F.desc("count")), "qualidade")
    # empresa e MEI: uma linha por CNPJ básico
    emp = spark.read.parquet(f"{LAGO}/bronze/empresas").drop("parte"); sim = spark.read.parquet(f"{LAGO}/bronze/simples").select("basico", (F.col("mei") == "S").alias("mei"))
    b = k.limpar(a.where("problema is null")).join(k.uma(emp), "basico", "left").join(sim, "basico", "left").withColumn("mei", F.coalesce("mei", F.lit(False)))
    b.write.mode("overwrite").option("compression", "zstd").parquet(f"{LAGO}/prata")
    p = spark.read.parquet(f"{LAGO}/prata"); n = p.count()
    r = p.agg(F.sum(F.col("natureza").isNull().cast("int")).alias("sem empresa"), F.sum(F.concat("basico", "ordem").rlike("[A-Z]").cast("int")).alias("com letra")).collect()[0]
    rep = p.groupBy("basico", "ordem").count().where("count > 1").count()
    der = emp.groupBy("basico").count().where("count > 1").count()
    entrou = a.where("problema is null").count()
    spark.createDataFrame([("estabelecimentos na prata", n), ("linhas que deveriam entrar", entrou), ("CNPJ repetido", rep), ("empresa repetida no cadastro, unificada", der), ("sem empresa correspondente", r[0]), ("CNPJ com letra", r[1])], ["item", "linhas"]).toPandas().to_csv(f"{SAIDA}/prata.csv", sep=";", index=False)
    assert n == entrou, "a junção criou ou perdeu linhas"
    cronometro("prata", ini, n)

def ouro(spark):
    ini = time.time(); p = spark.read.parquet(f"{LAGO}/prata")
    salvar(p.groupBy("situacao", "matriz", "mei").count().orderBy("situacao", "matriz", "mei"), "situacao")
    ano = p.where("matriz").select(F.year("abertura").alias("ano"), F.lit("abriu").alias("fato"), "mei").unionAll(p.where("matriz and situacao = '08'").select(F.year("quando"), F.lit("fechou"), "mei"))
    salvar(ano.groupBy("ano", "fato", "mei").count().orderBy("ano", "fato", "mei"), "ano")
    t = p.where("situacao = '02' and uf <> 'EX'").withColumn("tipo", k.tipo())
    salvar(t.groupBy("uf", "municipio").agg(F.count("*").alias("ativos"), F.sum(F.col("mei").cast("int")).alias("mei"), *[F.sum((F.col("tipo") == n).cast("int")).alias(n) for n in k.TIPOS]).na.fill(0).orderBy("uf", "municipio"), "cidade")
    salvar(p.where("situacao = '02'").groupBy("natureza").count().orderBy(F.desc("count"), "natureza"), "natureza")
    cronometro("ouro", ini)

if __name__ == "__main__":
    os.makedirs(LAGO, exist_ok=True); os.makedirs(SAIDA, exist_ok=True); spark = k.sessao()
    with open(f"{LAGO}/municipios.csv", "wb") as o: subprocess.run(["unzip", "-p", f"{ZIPS}/Municipios.zip"], stdout=o, check=True)
    bronze(spark, "estabelecimentos", "Estabelecimentos?.zip"); bronze(spark, "empresas", "Empresas?.zip"); bronze(spark, "simples", "Simples.zip")
    prata(spark); ouro(spark); spark.stop()
    with open(f"{SAIDA}/tempos.csv", "w") as o: o.write("etapa;segundos;linhas\n" + "".join(f"{a};{b};{'' if c is None else c}\n" for a, b, c in tempos))
    print("fim", flush=True)
