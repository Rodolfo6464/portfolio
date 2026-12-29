-- Nenhuma hora pode aparecer duas vezes no mesmo subsistema.
select instante, subsistema, count(*) as vezes from {{ ref('horario') }} group by all having count(*) > 1
