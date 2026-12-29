-- 1. Quem empurrou a taxa das pessoas: efeito taxa (a modalidade piorou) e efeito peso (a modalidade cresceu ou encolheu).
create table credito.decomposicao as
with fim as (select max(mes) as mes from credito.modalidade), peso as (
    select m.nome, m.mes, m.taxa, m.atraso, m.saldo / sum(m.saldo) over (partition by m.mes) as peso, sum(m.atraso) over (partition by m.mes) / sum(m.saldo) over (partition by m.mes) * 100 as geral
    from credito.modalidade m
)
select j.meses, b.nome, round(a.taxa, 2) as "taxa antes", round(b.taxa, 2) as "taxa agora", round(100 * b.peso, 1) as "peso (%)",
       round((a.peso + b.peso) / 2 * (b.taxa - a.taxa), 4) as "efeito taxa",
       round((b.peso - a.peso) * ((a.taxa + b.taxa) / 2 - (a.geral + b.geral) / 2), 4) as "efeito peso",
       round(b.atraso - a.atraso, 0) as "atraso a mais (R$ mi)", round(b.geral - a.geral, 4) as "variacao geral"
from (values (12), (24)) j(meses) cross join fim
join peso b on b.mes = fim.mes
join peso a on a.nome = b.nome and a.mes = (fim.mes - make_interval(months => j.meses))::date
order by 1, 6 + 0 desc, 2;

-- 2. Quando cada modalidade virou: último ponto mais baixo da média de três meses nos últimos oito anos.
create table credito.virada as
with suave as (
    select nome, mes, taxa, avg(taxa) over (partition by nome order by mes rows 2 preceding) as media
    from credito.modalidade
), janela as (
    select *, first_value(mes) over (partition by nome order by media, mes desc) as fundo, max(mes) over () as fim
    from suave where mes > (select max(mes) from suave) - interval '96 months'
)
select f.nome, f.mes as fundo, round(f.media, 2) as "taxa no fundo", round(u.media, 2) as "taxa agora", round(u.media / f.media, 1) as vezes
from janela f join janela u on u.nome = f.nome and u.mes = u.fim
where f.mes = f.fundo order by 2, 1;

-- 3. Quem anda na frente: correlação entre a variação em 12 meses da modalidade e a do resto da carteira, k meses depois.
create table credito.antecedencia as
with base as (
    select nome, mes, taxa, 100 * (sum(atraso) over w - atraso) / (sum(saldo) over w - saldo) as resto
    from credito.modalidade window w as (partition by mes)
), v as (
    select nome, mes, taxa - lag(taxa, 12) over w as d, resto - lag(resto, 12) over w as r
    from base window w as (partition by nome order by mes)
), par as (
    select a.nome, k, p.periodo, corr(a.d, b.r) as c, count(*) as n
    from v a cross join generate_series(-12, 12) k join v b on b.nome = a.nome and b.mes = (a.mes + make_interval(months => k))::date
    join (values ('tudo', date '2012-03-01', date '2100-01-01'), ('primeira metade', date '2012-03-01', date '2019-06-01'), ('segunda metade', date '2019-07-01', date '2100-01-01')) p(periodo, de, ate)
      on a.mes between p.de and p.ate and b.mes between p.de and p.ate
    where a.d is not null and b.r is not null
    group by 1, 2, 3
)
select distinct on (periodo, nome) periodo, nome, k as "meses de antecedencia", round(c::numeric, 2) as correlacao, n as pares
from par order by periodo, nome, c desc, abs(k);

-- 4. Onde: estados, com posição, variação em 12 meses e recorde próprio desde 2004.
create table credito.estado as
with e as (
    select nome, mes, taxa, saldo, atraso, lag(taxa, 12) over w as antes, max(taxa) over w as recorde, first_value(mes) over (partition by nome order by taxa desc, mes desc) as "mes do recorde"
    from credito.carteira where grupo = 'estado' and publico = 'pessoas' window w as (partition by nome order by mes)
)
select rank() over (order by taxa desc) as posicao, nome as uf, mes, taxa, taxa - antes as "em 12 meses", rank() over (order by taxa - antes desc) as "posicao da piora", round(saldo / 1000, 1) as "saldo (R$ bi)", round(atraso / 1000, 2) as "atraso (R$ bi)", "mes do recorde"
from e where mes = (select max(mes) from e) order by 1;

create table credito.regiao as
select nome as regiao, mes, taxa from credito.carteira where grupo = 'regiao' and publico = 'pessoas' and mes >= '2012-01-01' order by 2, 1;

create table credito.historico as
select mes, nome, round(taxa, 2) as taxa, round(saldo) as saldo from credito.modalidade
union all select mes, nome, taxa, saldo from credito.carteira where grupo = 'total' and taxa is not null order by 1, 2;

create table credito.potiguar as
select mes, max(taxa) filter (where nome = 'RN') as rn, max(taxa) filter (where nome = 'Nordeste') as nordeste, max(saldo) filter (where nome = 'RN') as "saldo rn"
from credito.carteira where publico = 'pessoas' and nome in ('RN', 'Nordeste') group by 1 order by 1;
