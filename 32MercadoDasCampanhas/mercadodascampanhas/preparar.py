"""Junta as despesas de campanha do TSE com a data de abertura das empresas e tira nomes, CPF e CNPJ.

Espera em dados/bruto: despesas_contratadas_candidatos_2024_BRASIL.csv (TSE, em UTF-8) e est*.parquet (Receita, só CNPJ, abertura, CNAE e estado).
Candidatos, municípios e empresas viram números. Só as três plataformas de anúncio e pagamento mantêm o nome. Pessoas físicas entram somadas.
"""
from pathlib import Path

import duckdb

DADOS = Path(__file__).parent / "dados"
PLATAFORMA = {"13347016000117": "Facebook", "25021356000132": "Dlocal", "14796606000190": "Adyen"}


def preparar():
    con = duckdb.connect()
    con.execute("set memory_limit = '4GB'")
    arq = (DADOS / "bruto" / "despesas_contratadas_candidatos_2024_BRASIL.csv").as_posix()
    con.execute(f"""create table d as select SG_UF as uf, SG_UE as ue, DS_CARGO as cargo, SQ_CANDIDATO as cand, NR_CPF_CNPJ_FORNECEDOR as doc, NM_FORNECEDOR_RFB as nome, DS_ORIGEM_DESPESA as segmento,
            try_strptime(DT_DESPESA, '%d/%m/%Y') as dia, cast(replace(VR_DESPESA_CONTRATADA, ',', '.') as decimal(18, 2)) as valor
        from read_csv('{arq}', delim = ';', quote = '"', escape = '"', all_varchar = true, header = true, strict_mode = false, max_line_size = 10000000)""")
    con.execute("delete from d where valor <= 0 or segmento like 'Doações financeiras%'")
    for t, c in (("candidato", "cand"), ("cidade", "ue"), ("empresa", "doc")):
        con.execute(f"create table {t} as select {c} as chave, row_number() over (order by hash({c}), {c}) as id from (select distinct {c} from d where {'length(doc) = 14' if c == 'doc' else 'true'})")
    con.execute(f"create table est as select b || o || dv as doc, try_strptime(ini, '%Y%m%d') as abertura, cnae, uf from '{(DADOS / 'bruto').as_posix()}/est*.parquet' where b || o || dv in (select chave from empresa)")
    nome = " ".join(f"when chave = '{k}' then '{v}'" for k, v in PLATAFORMA.items())
    grava = lambda q, n: con.execute(f"copy ({q}) to '{(DADOS / n).as_posix()}' (delimiter ';', header)")
    grava(f"select e.id, case {nome} end as plataforma, s.uf, s.cnae, strftime(s.abertura, '%Y-%m-%d') as abertura from empresa e left join est s on s.doc = e.chave order by e.id", "empresas.csv.gz")
    grava("""select c.id as candidato, u.id as cidade, d.uf, d.cargo, e.id as empresa, d.segmento, strftime(date_trunc('month', d.dia), '%Y-%m-%d') as mes, sum(d.valor) as valor, count(*) as itens
        from d join candidato c on c.chave = d.cand join cidade u on u.chave = d.ue left join empresa e on e.chave = d.doc group by all order by all""", "despesas.csv.gz")
    grava("select u.id as cidade, any_value(d.uf) as uf from d join cidade u on u.chave = d.ue group by 1 order by 1", "cidades.csv")
    print(con.execute("select count(*), sum(valor), count(distinct cand), (select count(*) from empresa), (select count(*) from est), (select count(*) from est where abertura is null) from d").fetchall())


if __name__ == "__main__":
    preparar()
