"""Monta as duas listas de fornecedores a partir do Portal da Transparência, sem CNPJ e sem pessoas.

notas.csv: nome como a empresa escreveu na nota fiscal. cadastro.csv: nome no arquivo de pagamentos.
gabarito.csv: número interno da empresa (a raiz do CNPJ trocada por um número). O modelo não lê esse arquivo.
"""
from pathlib import Path

import duckdb

DADOS = Path(__file__).parent / "dados"
EMPRESA = r"\b(LTDA|LIMITADA|S/?A|S\.A\.?|EIRELI|ME|EPP|CIA|COMPANHIA|COMERCIO|COMERCIAL|COM|INDUSTRIA|IND|SERVICOS?|DISTRIBUIDORA|IMPORTACAO|COOPERATIVA|ASSOCIACAO|FUNDACAO|INSTITUTO|CONSTRUTORA|CONSTRUCOES|ENGENHARIA|EMPREENDIMENTOS|POSTO|HOSPITALAR|FARMACEUTICA|EDITORA|TECNOLOGIA|INFORMATICA|SOLUCOES|REPRESENTACOES|TRANSPORTES|EQUIPAMENTOS|PRODUTOS|MATERIAIS|ALIMENTOS|LABORATORIO|SISTEMAS|GRUPO|HOLDING)\b"


def preparar():
    con = duckdb.connect()
    ler = lambda arq: f"read_csv('{(DADOS / 'bruto' / arq).as_posix()}', delim = ';', quote = '\"', encoding = 'latin-1', all_varchar = true, header = true, strict_mode = false, escape = '\"', max_line_size = 10000000)"
    valido = lambda c: rf"regexp_full_match({c}, '\d{{14}}')"
    con.execute(f"""create table n as select "CPF/CNPJ Emitente" as doc, mode("RAZÃO SOCIAL EMITENTE") as nome, mode("UF EMITENTE") as uf, mode("MUNICÍPIO EMITENTE") as municipio, count(*) as notas, sum(cast(replace("VALOR NOTA FISCAL", ',', '.') as decimal(18, 2))) as valor
        from {ler('*_NotaFiscal.csv')} where {valido('"CPF/CNPJ Emitente"')} group by 1""")
    con.execute(f"""create table c as select "Código do Favorecido" as doc, mode("Favorecido") as nome, mode("UF Favorecido") as uf, mode("Município Favorecido") as municipio
        from {ler('EmendasParlamentares_PorFavorecido.csv')} where {valido('"Código do Favorecido"')} and "Natureza Jurídica" not like 'Empresário%' and "Natureza Jurídica" not ilike '%pessoa física%' group by 1""")
    for t in "nc":  # só nomes com palavra de empresa; nome com CPF dentro sai
        con.execute(f"delete from {t} where not regexp_matches(strip_accents(upper(nome)), '{EMPRESA}') or regexp_matches(nome, '\\d{{9,}}|\\d{{2,3}}\\.\\d{{3}}\\.\\d{{3}}')")
    con.execute("create table e as select raiz, row_number() over (order by hash(raiz), raiz) as empresa from (select left(doc, 8) as raiz from n union select left(doc, 8) from c)")
    con.execute("create table nn as select 'N' || row_number() over (order by nome, municipio, doc) as id, * from n")
    con.execute("create table cc as select 'C' || row_number() over (order by nome, municipio, doc) as id, * from c")
    grava = lambda q, nome: con.execute(f"copy ({q}) to '{(DADOS / nome).as_posix()}' (delimiter ';', header)")
    grava("select id, nome, uf, municipio, notas, valor from nn order by id", "notas.csv")
    grava("select id, nome, uf, municipio from cc order by id", "cadastro.csv")
    grava("select id, empresa from (select id, doc from nn union all select id, doc from cc) join e on raiz = left(doc, 8) order by id", "gabarito.csv")
    print(con.execute("select (select count(*) from nn), (select count(*) from cc), (select count(*) from nn where left(doc, 8) in (select left(doc, 8) from cc)), (select count(*) from nn join cc using (doc)), (select count(*) from nn a join cc b using (doc) where a.nome <> b.nome)").fetchall())


if __name__ == "__main__":
    preparar()
