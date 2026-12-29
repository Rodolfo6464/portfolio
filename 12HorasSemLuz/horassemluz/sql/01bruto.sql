-- Lê os arquivos da ANEEL como vieram e mede a repetição de linhas.
-- {interrupcoes}, {indicadores} e {limites} são trocados pelo rodar.py.
create or replace table bruto as
select
    IdeConjuntoUnidadeConsumidora      as conjunto,
    trim(DscConjuntoUnidadeConsumidora) as nome,
    trim(SigAgente)                    as distribuidora,
    DscAlimentadorSubestacao           as alimentador,
    NumOrdemInterrupcao                as ordem,
    DscTipoInterrupcao                 as tipo,
    IdeMotivoInterrupcao               as motivo,
    DatInicioInterrupcao               as inicio,
    DatFimInterrupcao                  as fim,
    DscFatoGeradorInterrupcao          as causa,
    NumNivelTensao                     as tensao,
    NumUnidadeConsumidora              as atingidos,
    NumConsumidorConjunto              as consumidores,
    year(DatInicioInterrupcao)         as ano,
    count(*)                           as copias
from read_parquet({interrupcoes}, union_by_name = true)
group by all;

create or replace table repeticao as
select ano, sum(copias) as linhas, count(*) as "linhas unicas",
       count(*) filter (copias % 2 = 0) as "unicas em numero par",
       round(sum(copias) / count(*), 4) as "copias por linha"
from bruto group by ano order by ano;

create or replace table oficial as
with base as (
    select IdeConjUndConsumidoras as conjunto, trim(SigAgente) as distribuidora,
           AnoIndice as ano, NumPeriodoIndice as mes, SigIndicador as indicador,
           max(VlrIndiceEnviado) as valor
    from read_parquet({indicadores})
    where AnoIndice in (2024, 2025)
    group by all
)
select conjunto, distribuidora, ano, mes,
       max(valor) filter (indicador = 'DEC')    as dec,
       max(valor) filter (indicador = 'FEC')    as fec,
       max(valor) filter (indicador = 'NumCon') as consumidores,
       max(valor) filter (indicador = 'DECINE') as emergencia,
       sum(valor) filter (indicador in ('DECINC', 'DECIPC')) as "dia critico"
from base group by all;

create or replace table limite as
select IdeConjUndConsumidoras::bigint as conjunto, AnoLimiteQualidade::int as ano,
       max(replace(VlrLimite, ',', '.')::double) as limite
from read_csv({limites}, delim = ';', header = true, all_varchar = true)
where SigIndicador = 'DEC' and AnoLimiteQualidade in ('2024', '2025')
group by all;
