"""As três camadas em PySpark: bronze (como veio), prata (limpa e testada) e ouro (respostas)."""
from pyspark.sql import SparkSession, functions as F, types as T

EST = ["basico", "ordem", "dv", "matriz", "fantasia", "situacao", "data situacao", "motivo", "cidade exterior", "pais", "abertura", "cnae", "cnae secundaria",
       "tipo logradouro", "logradouro", "numero", "complemento", "bairro", "cep", "uf", "municipio", "ddd1", "telefone1", "ddd2", "telefone2", "dddfax", "fax", "email", "situacao especial", "data especial"]
EMP = ["basico", "razao social", "natureza", "qualificacao", "capital", "porte", "ente"]
SIM = ["basico", "simples", "entrada simples", "saida simples", "mei", "entrada mei", "saida mei"]
# nome, endereço, telefone e email são barrados na porta: não chegam nem ao bronze
FICA = {"estabelecimentos": ["basico", "ordem", "dv", "matriz", "situacao", "data situacao", "motivo", "abertura", "cnae", "uf", "municipio"],
        "empresas": ["basico", "natureza", "porte"], "simples": ["basico", "mei"]}
COLUNAS = {"estabelecimentos": EST, "empresas": EMP, "simples": SIM}

def sessao(memoria="4g", nucleos=2, partes=48):
    s = (SparkSession.builder.master(f"local[{nucleos}]").appName("cnpj").config("spark.driver.memory", memoria).config("spark.sql.shuffle.partitions", partes)
         .config("spark.ui.enabled", "false")
         .config("spark.sql.csv.parser.columnPruning.enabled", "false")  # sem isto a linha quebrada passa despercebida
        .config("spark.sql.session.timeZone", "UTC").config("spark.sql.ansi.enabled", "false")
         .config("spark.driver.extraJavaOptions", "-XX:+UseG1GC").getOrCreate())
    s.sparkContext.setLogLevel("ERROR"); return s

def ler(spark, tabela, arquivo):
    """Lê o arquivo original. Linha que não tem o número certo de colunas vai marcada em 'quebrada'."""
    esquema = T.StructType([T.StructField(c, T.StringType()) for c in COLUNAS[tabela]] + [T.StructField("quebrada", T.StringType())])
    d = (spark.read.schema(esquema).option("sep", ";").option("quote", '"').option("escape", '"').option("encoding", "ISO-8859-1")
         .option("mode", "PERMISSIVE").option("columnNameOfCorruptRecord", "quebrada").csv(arquivo))
    return d.select(*FICA[tabela], F.col("quebrada").isNotNull().alias("quebrada"))

PESOS = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

def digitos(base):
    """Os dois dígitos do CNPJ. Vale também para o CNPJ com letras: cada caractere entra como código ASCII menos 48."""
    v = [F.ascii(F.substring(base, i + 1, 1)) - 48 for i in range(12)]
    def d(valores, pesos):
        r = sum((x * p for x, p in zip(valores, pesos)), F.lit(0)) % 11
        return F.when(r < 2, 0).otherwise(11 - r)
    d1 = d(v, PESOS); d2 = d(v + [d1], [6] + PESOS)
    return F.concat(d1.cast("string"), d2.cast("string"))

def data(c):
    d = F.to_date(F.when(F.length(c) == 8, F.col(f"`{c}`") if isinstance(c, str) else c), "yyyyMMdd")
    return d

def problemas(d, municipios):
    """Contrato da camada prata: uma linha só passa se nenhuma regra falhar. A primeira que falha é o motivo."""
    d = d.join(F.broadcast(municipios.select(F.col("codigo").alias("municipio"), F.lit(True).alias("temmunicipio"))), "municipio", "left")
    ab, si = data("abertura"), data("data situacao")
    regras = [("linha quebrada", F.col("quebrada")),
              ("dígito do CNPJ não confere", F.coalesce(digitos(F.concat("basico", "ordem")) != F.col("dv"), F.lit(True))),
              ("situação fora da lista", ~F.coalesce(F.col("situacao").isin("01", "02", "03", "04", "08"), F.lit(False))),
              ("data de abertura inválida", ab.isNull() | (ab > F.lit("2026-12-31"))),
              ("situação mudou antes de abrir", F.coalesce(si < ab, F.lit(False))),
              ("município não existe", F.col("temmunicipio").isNull())]
    m = F.lit(None).cast("string")
    for nome, falha in reversed(regras): m = F.when(falha, nome).otherwise(m)
    return d.withColumn("problema", m).drop("temmunicipio")

def limpar(d):
    return d.select("basico", "ordem", (F.col("matriz") == "1").alias("matriz"), "situacao", data("data situacao").alias("quando"), "motivo", data("abertura").alias("abertura"), "cnae", "uf", "municipio")

def uma(empresas):
    """Uma linha por empresa. Se o cadastro repete, fica a de cadastro mais completo, sempre a mesma."""
    return empresas.groupBy("basico").agg(F.max(F.struct(F.col("porte").isNotNull().alias("cheio"), "natureza", "porte")).alias("m")).select("basico", "m.natureza", "m.porte")

TIPOS = {"Farmácia": ["4771701", "4771702"], "Padaria": ["1091102", "4721102"], "Mercado e mercadinho": ["4711301", "4711302", "4712100"], "Salão de beleza": ["9602501"], "Oficina mecânica": ["4520001"],
         "Academia": ["9313100"], "Pet shop": ["4789004"], "Restaurante e lanchonete": ["5611201", "5611203"], "Dentista": ["8630504"], "Material de construção": ["4744005", "4744099"], "Escola de idiomas": ["8593700"], "Ótica": ["4774100"]}

def tipo(c="cnae"):
    e = F.lit(None).cast("string")
    for n, k in TIPOS.items(): e = F.when(F.col(c).isin(k), n).otherwise(e)
    return e
