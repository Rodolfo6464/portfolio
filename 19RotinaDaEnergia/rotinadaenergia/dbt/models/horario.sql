-- Limpa o que vem do ONS. Desde 2026 o código do subsistema vem com espaços no fim ("NE   ").
select dia, instante, trim(subsistema) as subsistema,
       hidraulica, termica, eolica, greatest(solar, 0) as solar, carga, intercambio,
       hidraulica + termica + eolica + solar as geracao,
       hidraulica + termica + eolica + solar - carga - intercambio as sobra
from {{ source('bruto', 'balanco') }}
