select date_trunc('month', dia)::date as mes, subsistema, count(*) as dias, count(*) filter (situacao <> 'ok') as emquarentena,
       100 * sum(eolica + solar) filter (situacao = 'ok') / sum(carga) filter (situacao = 'ok') as ventoesol,
       sum(horascobertas) filter (situacao = 'ok') as horascobertas, 24 * count(*) filter (situacao = 'ok') as horas,
       avg(exportacao) filter (situacao = 'ok') as exportacaomedia
from {{ ref('diario') }} group by all
