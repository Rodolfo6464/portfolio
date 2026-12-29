-- O último dia confiável do Nordeste contra a média dos mesmos dias da semana nas quatro semanas anteriores.
with d as (select * from {{ ref('diario') }} where subsistema = 'NE' and situacao = 'ok'),
ultimo as (select max(dia) as dia from d),
longo as (
    select dia, fonte, gwh from d
    unpivot (gwh for fonte in (hidraulica, termica, eolica, solar, carga, exportacao))
)
select u.dia, l.fonte, any_value(l.gwh) as gwh,
       avg(a.gwh) as referencia, count(a.gwh) as diasnareferencia,
       100 * (any_value(l.gwh) / nullif(avg(a.gwh), 0) - 1) as variacao
from ultimo u
join longo l on l.dia = u.dia
left join longo a on a.fonte = l.fonte and a.dia in (u.dia - 7, u.dia - 14, u.dia - 21, u.dia - 28)
group by u.dia, l.fonte
