"""Recorta o cadastro de CNPJ para as empresas do RN abertas desde 2015, sem nome e sem CNPJ.

Precisa dos arquivos da Receita (dezembro de 2026) numa pasta: Empresas0..9.zip, Simples.zip e a pasta pq/
com os Estabelecimentos já em parquet (b, sit, dsit, mot, ini, cnae, uf, mun, mf). Uso: python preparar.py PASTA
"""
import subprocess, sys, tempfile
import duckdb

RAIZ = sys.argv[1]; TMP = tempfile.mkdtemp(); EST = f"{RAIZ}/pq/est*.parquet"
c = duckdb.connect()
K = {x[0].encode() for x in c.execute(f"select distinct b from '{EST}' where uf='RN' and mf='1' and ini>='20150101'").fetchall()}

def linhas(arq):
    p = subprocess.Popen(["unzip", "-p", f"{RAIZ}/{arq}"], stdout=subprocess.PIPE, bufsize=1 << 20)
    for l in p.stdout:
        if l[1:9] in K: yield l.decode("latin-1").strip()[1:-1].split('";"')

with open(f"{TMP}/emp.csv", "w") as o:
    for i in range(10):
        for r in linhas(f"Empresas{i}.zip"): o.write(f"{r[0]};{r[-5]};{r[-2]}\n")
with open(f"{TMP}/sim.csv", "w") as o:
    for r in linhas("Simples.zip"): o.write(";".join([r[0], r[4], r[5], r[6]]) + "\n")

c.execute(f"""copy (with e as (select column0 b,column1 nat,column2 porte from read_csv('{TMP}/emp.csv',delim=';',header=false,all_varchar=true)), s as (select column0 b,column2 meiini, column1 meihoje, column3 meifim from read_csv('{TMP}/sim.csv',delim=';',header=false,all_varchar=true)),

 x as (select t.*,e.nat,e.porte,s.meiini,s.meihoje,s.meifim from '{EST}' t join e using(b) left join s using(b) where t.uf='RN' and t.mf='1' and ini>='20150101')
 select row_number() over (order by hash(b),b) as id, strptime(ini,'%Y%m%d')::date as abertura, sit as situacao, try_strptime(nullif(dsit,'0'),'%Y%m%d')::date as "data da situacao", mot as motivo, left(cnae,2) as divisao, left(cnae,5) as classe, mun as municipio, nat as natureza, porte, (nat='2135' and coalesce(meiini,'00000000') not in ('00000000','') and try_strptime(meiini,'%Y%m%d')::date <= strptime(ini,'%Y%m%d')::date + 30)::int as mei, (nat='2135' and (coalesce(meihoje,'N')='S' or (sit='08' and meiini not in ('00000000','') and abs(date_diff('day',try_strptime(nullif(meifim,'00000000'),'%Y%m%d')::date,try_strptime(nullif(dsit,'0'),'%Y%m%d')::date))<=31)))::int as "mei hoje" from x order by 1) to 'dados/empresas.csv.gz' (delimiter ';',header)""")
print(c.execute(f"select count(*),sum(mei),min(abertura),max(abertura),max(\"data da situacao\") from 'dados/empresas.csv.gz'").fetchall())
