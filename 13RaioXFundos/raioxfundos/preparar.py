"""Transforma os arquivos da CVM nas três tabelas que o Power BI lê: dFundo, fMensal e fCDI.

O universo é a foto de 31/12/2024: fundos abertos ao público geral, com pelo menos R$ 10 milhões e 100 cotistas.
Os que fecharam depois continuam na conta até a última cota válida.
"""
from pathlib import Path

import duckdb

AQUI = Path(__file__).parent
BRUTO, DADOS = (AQUI / "dados" / "bruto").as_posix(), AQUI / "dados"
INICIO, FIM = "2024-12-31", "2026-11-30"

SQL = f"""
create table diario as
select k, sub, d, cota, pl, captacao, resgate, cotistas from (
    select regexp_replace(CNPJ_FUNDO_CLASSE, '[^0-9]', '', 'g') as k, coalesce(ID_SUBCLASSE, '') as sub, DT_COMPTC::date as d,
           VL_QUOTA::double as cota, VL_PATRIM_LIQ::double as pl, CAPTC_DIA::double as captacao, RESG_DIA::double as resgate, NR_COTST::bigint as cotistas,
           -- no dia em que o fundo migra para a norma nova, ele aparece duas vezes: fica o registro novo
           row_number() over (partition by CNPJ_FUNDO_CLASSE, ID_SUBCLASSE, DT_COMPTC
                              order by (TP_FUNDO_CLASSE = 'CLASSES - FIF') desc, VL_PATRIM_LIQ::double desc, NR_COTST::bigint desc) as ordem
    from read_csv('{BRUTO}/inf_diario_fi_*.csv', delim = ';', header = true, all_varchar = true, union_by_name = true))
where ordem = 1 and cota > 0;

-- dados do fundo como eram no fim de 2024: o extrato mais recente até aquela data
create table extrato as
select * exclude (ordem) from (
    select regexp_replace(CNPJ_FUNDO_CLASSE, '[^0-9]', '', 'g') as k, DENOM_SOCIAL as nome, DT_COMPTC::date as dt, CONDOM as condominio, PUBLICO_ALVO as publico,
           CLASSE_ANBIMA as anbima, TAXA_ADM::double as taxa, coalesce(EXISTE_TAXA_PERFM, 'N') as performance,
           row_number() over (partition by regexp_replace(CNPJ_FUNDO_CLASSE, '[^0-9]', '', 'g') order by DT_COMPTC::date desc, filename desc, DENOM_SOCIAL) as ordem
    from read_csv('{BRUTO}/extrato*.csv', delim = ';', header = true, all_varchar = true, ignore_errors = true, quote = '', union_by_name = true, filename = true)
    where DT_COMPTC::date <= date '{INICIO}') where ordem = 1;

create table cdi as
select strptime(data, '%d/%m/%Y')::date as d, valor::double / 100 as taxa from read_json('{BRUTO}/cdi.json');
-- índice do CDI: a taxa do dia rende até o dia útil seguinte
create table indice as
select d, exp(coalesce(sum(ln(1 + taxa)) over (order by d rows between unbounded preceding and 1 preceding), 0)) as i
from (from cdi union all select date '{FIM}' + 1, 0);

create table universo as
select row_number() over (order by d.pl desc, e.k) as id, e.*, d.pl as pl0, d.cotistas as cotistas0, d.cota as cota0,
       exists (select 1 from diario x where x.k = e.k and x.sub <> '') as subclasses
from extrato e join diario d on d.k = e.k and d.sub = '' and d.d = date '{INICIO}'
where e.publico = 'PÚBLICO EM GERAL' and e.condominio = 'ABERTO' and d.pl >= 1e7 and d.cotistas >= 100;

-- série diária até a última cota válida: no encerramento, sobram cotas residuais sem patrimônio que distorcem o retorno
create table serie as
select u.id, d.* exclude (k, sub) from diario d join universo u using (k)
where d.sub = '' and d.d >= date '{INICIO}' and not u.subclasses
  and d.d <= (select max(x.d) from diario x where x.k = u.k and x.sub = '' and (x.pl >= 0.01 * u.pl0 or x.d = date '{FIM}'));

create table fim_de_mes as
select id, date_trunc('month', d) as mes, max(d) as d from serie group by all;
create table mensal as
with p as (
    select f.id, f.mes, f.d, s.cota, s.pl, s.cotistas, i.i from fim_de_mes f join serie s using (id, d) join indice i on i.d = f.d),
q as (select *, lag(cota) over w as cota1, lag(i) over w as i1 from p window w as (partition by id order by d)),
m as (select id, date_trunc('month', d) as mes, sum(captacao) as captacao, sum(resgate) as resgate from serie where d > date '{INICIO}' group by all)
select q.id, q.d, q.cota / q.cota1 as fator, q.i / q.i1 as fatorcdi, q.pl, m.captacao, m.resgate, q.cotistas
from q join m using (id, mes) where q.cota1 is not null;

create table risco as
with r as (select id, d, cota / lag(cota) over (partition by id order by d) - 1 as r, cota / max(cota) over (partition by id order by d) - 1 as queda from serie)
select id, stddev_samp(r) * sqrt(252) as volatilidade, min(queda) as pior from r group by id;
"""

CATEGORIA = """case when anbima like 'AÇÕES%' then 'Ações' when anbima like 'MULTIMERCADO%' then 'Multimercado'
                     when anbima like 'RENDA FIXA%' then 'Renda fixa' when anbima like '%CAMBIAL%' then 'Cambial' else 'Outros' end"""


def executar(gravar=True):
    con = duckdb.connect()
    con.execute(SQL)
    con.execute(f"""create table dfundo as
        select u.id as IdFundo, u.k as CNPJ, regexp_replace(trim(u.nome), '\\s+', ' ', 'g') as Fundo, {CATEGORIA} as Categoria, coalesce(u.anbima, 'NÃO INFORMADA') as Anbima,
               u.taxa as TaxaAdm,
               case when u.taxa <= 0.3 then '1. até 0,3%' when u.taxa <= 0.7 then '2. de 0,3% a 0,7%' when u.taxa <= 1.2 then '3. de 0,7% a 1,2%'
                    when u.taxa <= 2 then '4. de 1,2% a 2%' else '5. acima de 2%' end as FaixaTaxa,
               case when u.performance = 'S' then 'Sim' else 'Não' end as TaxaPerformance,
               case when s.fim = date '{FIM}' then 'Ativo' else 'Encerrado' end as Situacao, s.fim as UltimaCota,
               round(u.pl0, 2) as PatrimonioInicial, u.cotistas0 as CotistasInicial, round(r.volatilidade, 6) as Volatilidade, round(r.pior, 6) as PiorQueda
        from universo u join (select id, max(d) as fim from serie group by id) s using (id) join risco r using (id)
        where u.id in (select id from mensal) order by IdFundo""")
    con.execute("""create table fmensal as select id as IdFundo, d as Data, round(fator, 10) as Fator, round(fatorcdi, 10) as FatorCDI, round(pl, 2) as Patrimonio,
                   round(captacao, 2) as Captacao, round(resgate, 2) as Resgate, cotistas as Cotistas from mensal order by IdFundo, Data""")
    # o CDI do mês vai do último dia útil do mês anterior ao último do mês
    con.execute(f"""create table fcdi as with f as (select max(d) as d from cdi group by date_trunc('month', d)),
                    g as (select f.d, i.i, lag(i.i) over (order by f.d) as i1 from f join indice i using (d))
                    select d as Data, round(i / i1, 10) as Fator from g where d > date '{INICIO}' order by d""")
    if gravar:
        for t, nome in (("dfundo", "dFundo"), ("fmensal", "fMensal"), ("fcdi", "fCDI")):
            con.execute(f"copy {t} to '{(DADOS / nome).as_posix()}.csv' (header, delimiter ';')")
    return con


if __name__ == "__main__":
    con = executar()
    print(con.sql("select count(*) as fundos, count(*) filter (Situacao = 'Encerrado') as encerrados, sum(PatrimonioInicial) / 1e12 as trilhoes, sum(CotistasInicial) / 1e6 as milhoes from dfundo"))
    print(con.sql("select subclasses, count(*) from universo group by 1"))
