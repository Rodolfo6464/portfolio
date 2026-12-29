-- Horas médias por consumidor no ano: soma das horas dividida pela média mensal de consumidores.
create or replace macro anual(h, c) as sum(h * c) / (sum(c) / 12);

create or replace table brasil as
select ano,
       round(anual("dec refeito", consumidores), 2)        as "conta no DEC",
       round(anual("critico refeito", consumidores), 2)    as "dia critico",
       round(anual("emergencia refeita", consumidores), 2) as "emergencia",
       round(anual("externa refeita", consumidores), 2)    as "origem externa",
       round(anual("dec refeito" + "critico refeito" + "emergencia refeita" + "externa refeita", consumidores), 2) as "total sem luz"
from painel group by ano order by ano;

create or replace table distribuidoras as
with a as (
    select distribuidora, ano, sum(consumidores) / 12 as consumidores,
           anual("dec refeito", consumidores) as dec, anual(dec, consumidores) as "dec oficial",
           anual("dec refeito" + "critico refeito" + "emergencia refeita" + "externa refeita", consumidores) as total
    from painel group by all
)
select ano, distribuidora, round(consumidores)::bigint as consumidores, round("dec oficial", 2) as "dec oficial",
       round(dec, 2) as "dec refeito", round(total, 2) as "total sem luz", round(total - dec, 2) as "fora da conta",
       rank() over (partition by ano order by dec)   as "posicao pelo dec",
       rank() over (partition by ano order by total) as "posicao pelo total"
from a order by ano, total desc, distribuidora;

create or replace table limites as
with a as (
    select conjunto, any_value(distribuidora) as distribuidora, ano, avg(consumidores) as consumidores, sum("dec refeito") as dec,
           sum("dec refeito" + "critico refeito" + "emergencia refeita" + "externa refeita") as total
    from painel group by conjunto, ano having count(*) = 12
)
select a.ano, count(*) as conjuntos,
       round(100 * avg((dec > limite)::int), 1)   as "acima do limite pelo dec (%)",
       round(100 * avg((total > limite)::int), 1) as "acima do limite pelo total (%)",
       round(sum(consumidores) filter (dec > limite) / 1e6, 1)   as "milhoes de consumidores, dec",
       round(sum(consumidores) filter (total > limite) / 1e6, 1) as "milhoes de consumidores, total"
from a join limite l using (conjunto, ano) group by a.ano order by a.ano;

create or replace table meses as
select ano, mes,
       round(sum("dec refeito" * consumidores) / sum(consumidores), 3) as "conta no DEC",
       round(sum(("critico refeito" + "emergencia refeita" + "externa refeita") * consumidores) / sum(consumidores), 3) as "fora da conta"
from painel group by all order by all;

create or replace table causas as
select ano, fato, count(*) as interrupcoes, round(sum(atingidos * horas) / 1e6, 2) as "milhoes de horas",
       round(100 * sum(atingidos * horas) / sum(sum(atingidos * horas)) over (partition by ano), 1) as "parte (%)"
from interrupcao where grupo <> 'só o próprio consumidor'
group by ano, fato qualify row_number() over (partition by ano order by sum(atingidos * horas) desc) <= 12
order by ano, "milhoes de horas" desc, fato;

-- Quanto das horas vem das maiores interrupções?
create or replace table concentracao as
with t as (
    select ano, atingidos * horas as peso,
           ntile(100) over (partition by ano order by atingidos * horas desc) as faixa
    from interrupcao where grupo <> 'só o próprio consumidor'
)
select ano, round(100 * sum(peso) filter (faixa = 1) / sum(peso), 1) as "1% maiores (%)",
       round(100 * sum(peso) filter (faixa <= 10) / sum(peso), 1) as "10% maiores (%)"
from t group by ano order by ano;

create or replace table potiguar as
select ano, conjunto, any_value(n.nome) as nome, round(avg(consumidores))::bigint as consumidores,
       round(sum("dec refeito"), 2) as dec, any_value(l.limite) as limite,
       round(sum("dec refeito" + "critico refeito" + "emergencia refeita" + "externa refeita"), 2) as "total sem luz"
from painel p join (select conjunto, max(nome) as nome from bruto group by all) n using (conjunto)
left join limite l using (conjunto, ano)
where distribuidora = 'COSERN' group by ano, conjunto order by ano, "total sem luz" desc, conjunto;
