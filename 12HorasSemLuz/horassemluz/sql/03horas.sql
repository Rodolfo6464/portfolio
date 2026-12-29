-- DEC = soma de (consumidores atingidos x horas) dividida pelos consumidores do conjunto.
create or replace table mensal as
select i.conjunto, i.ano, i.mes,
       sum(atingidos * horas) filter (grupo = 'conta no DEC')                     as "horas dec",
       sum(atingidos)         filter (grupo = 'conta no DEC')                     as "vezes fec",
       sum(atingidos * horas) filter (grupo = 'situação de emergência')           as "horas emergencia",
       sum(atingidos * horas) filter (grupo = 'dia crítico')                      as "horas dia critico",
       sum(atingidos * horas) filter (grupo in ('origem externa', 'racionamento ou alívio de carga')) as "horas externas"
from interrupcao i group by all;

create or replace table painel as
select o.conjunto, o.distribuidora, o.ano, o.mes, o.consumidores, o.dec, o.fec, o.emergencia, o."dia critico" as critico,
       coalesce(m."horas dec", 0)         / o.consumidores as "dec refeito",
       coalesce(m."vezes fec", 0)         / o.consumidores as "fec refeito",
       coalesce(m."horas emergencia", 0)  / o.consumidores as "emergencia refeita",
       coalesce(m."horas dia critico", 0) / o.consumidores as "critico refeito",
       coalesce(m."horas externas", 0)    / o.consumidores as "externa refeita"
from oficial o
left join mensal m using (conjunto, ano, mes)
-- só distribuidoras que aparecem no arquivo de interrupções (as cooperativas ficam fora dele)
where o.consumidores > 0
  and o.distribuidora in (select distinct distribuidora from bruto);
