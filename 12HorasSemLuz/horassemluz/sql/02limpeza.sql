-- Uma linha por interrupção, com duração, grupo do motivo e causa padronizada.
create or replace view interrupcao as
with t as (
    select *, date_diff('second', inicio, fim) / 3600.0 as horas,
           -- a mesma causa vem escrita com ; - / e com ou sem acento
           string_split(regexp_replace(upper(strip_accents(causa)), '\s*[;/-]\s*', ';', 'g'), ';') as partes
    from bruto
)
select * exclude (partes, causa),
       month(inicio) as mes,
       case when motivo = 0 then 'conta no DEC'
            when motivo = 3 then 'situação de emergência'
            when motivo = 6 then 'dia crítico'
            when motivo = 8 then 'origem externa'
            when motivo in (5, 7) then 'racionamento ou alívio de carga'
            else 'só o próprio consumidor' end as grupo,
       coalesce(partes[3], 'NAO CLASSIFICADA') as origem,
       coalesce(partes[4], partes[3], 'NAO CLASSIFICADA') as fato
from t
-- a regra da ANEEL conta interrupções de 3 minutos ou mais
where horas >= 0.05 and ano in (2024, 2025);
