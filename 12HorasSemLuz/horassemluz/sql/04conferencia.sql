-- O cálculo próprio contra o número publicado pela ANEEL.
create or replace table conferencia as
select ano, count(*) as "conjuntos mes",
       round(100 * avg((abs("dec refeito" - dec) < 0.05)::int), 2) as "iguais ate 3 minutos (%)",
       round(sum(dec * consumidores) / sum(consumidores) * 12, 3)           as "dec oficial",
       round(sum("dec refeito" * consumidores) / sum(consumidores) * 12, 3) as "dec refeito",
       round(100 * (sum("dec refeito" * consumidores) / sum(dec * consumidores) - 1), 2) as "diferenca (%)",
       round(100 * (sum("fec refeito" * consumidores) / sum(fec * consumidores) - 1), 2) as "diferenca fec (%)"
from painel group by ano order by ano;

create or replace table divergentes as
select ano, distribuidora, count(*) as "conjuntos mes",
       round(100 * (sum("dec refeito" * consumidores) / sum(dec * consumidores) - 1), 1) as "diferenca (%)",
       round(100 * avg((abs("dec refeito" - dec) < 0.05)::int), 1) as "iguais ate 3 minutos (%)"
from painel group by all
having abs(sum("dec refeito" * consumidores) / sum(dec * consumidores) - 1) > 0.02
order by abs("diferenca (%)") desc, distribuidora, ano;

-- Meses em que a distribuidora tem DEC publicado, mas nenhuma interrupção no arquivo.
create or replace table lacunas as
select p.distribuidora, p.ano, p.mes, count(*) as conjuntos, count(*) filter (m.conjunto is null) as "sem registro",
       round(sum(p.dec * p.consumidores) / sum(p.consumidores), 2) as "dec oficial do mes"
from painel p left join mensal m using (conjunto, ano, mes)
group by all having "sem registro" > 0.9 * conjuntos
order by p.ano, p.distribuidora;

create or replace table "conferencia sem lacunas" as
select ano, count(*) as "conjuntos mes",
       round(100 * avg((abs("dec refeito" - dec) < 0.05)::int), 2) as "iguais ate 3 minutos (%)",
       round(100 * (sum("dec refeito" * consumidores) / sum(dec * consumidores) - 1), 2) as "diferenca (%)"
from painel where (distribuidora, ano, mes) not in (select (distribuidora, ano, mes) from lacunas)
group by ano order by ano;
