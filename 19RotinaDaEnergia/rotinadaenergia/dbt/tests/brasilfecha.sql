-- A carga do Brasil tem de ser a soma dos quatro subsistemas.
select dia, sum(carga) filter (subsistema <> 'SIN') - sum(carga) filter (subsistema = 'SIN') as diferenca
from {{ ref('diario') }} group by dia having abs(diferenca) > 0.01
