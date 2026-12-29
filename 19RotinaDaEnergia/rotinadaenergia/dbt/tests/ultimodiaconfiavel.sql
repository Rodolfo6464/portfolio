-- Aviso, não erro: o último dia recebido está em quarentena, e o boletim mostra um dia anterior.
{{ config(severity = 'warn') }}
select * from {{ ref('qualidade') }} where dia = (select max(dia) from {{ ref('qualidade') }}) and situacao <> 'ok'
