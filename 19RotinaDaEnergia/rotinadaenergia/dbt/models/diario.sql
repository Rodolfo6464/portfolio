-- Energia do dia em GWh, por subsistema, com a situação do dia ao lado.
select h.dia, h.subsistema, sum(h.hidraulica) / 1000 as hidraulica, sum(h.termica) / 1000 as termica, sum(h.eolica) / 1000 as eolica, sum(h.solar) / 1000 as solar,
       sum(h.carga) / 1000 as carga, sum(h.intercambio) / 1000 as exportacao,
       100 * sum(h.eolica + h.solar) / sum(h.carga) as ventoesol,
       count(*) filter (h.eolica + h.solar > h.carga) as horascobertas,
       any_value(q.situacao) as situacao
from {{ ref('horario') }} h join {{ ref('qualidade') }} q using (dia)
group by h.dia, h.subsistema
