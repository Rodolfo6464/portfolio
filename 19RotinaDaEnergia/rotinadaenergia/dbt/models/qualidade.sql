-- Um dia só é confiável se tiver 24 horas em todos os subsistemas e se geração menos consumo bater com a troca de energia.
with dia as (
    select dia, count(*) as linhas,
           max(abs(sobradia) / cargadia) as piorsobra,
           arg_max(subsistema, abs(sobradia) / cargadia) as onde
    from (select dia, subsistema, sum(sobra) as sobradia, sum(carga) as cargadia from {{ ref('horario') }} where subsistema <> 'SIN' group by all)
    group by dia
), horas as (
    select dia, count(*) as registros, count(distinct subsistema) as subsistemas from {{ ref('horario') }} group by dia
)
select dia, registros, subsistemas, round(piorsobra, 4) as piorsobra, onde,
       case when registros <> 120 or subsistemas <> 5 then 'incompleto'
            when piorsobra > {{ var('tolerancia') }} then 'não fecha'
            else 'ok' end as situacao
from dia join horas using (dia)
