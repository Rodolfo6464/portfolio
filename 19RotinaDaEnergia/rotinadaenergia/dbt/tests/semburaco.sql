-- Não pode faltar dia entre o primeiro e o último.
select d::date as dia from generate_series((select min(dia)::timestamp from {{ ref('qualidade') }}), (select max(dia)::timestamp from {{ ref('qualidade') }}), interval 1 day) t(d)
where d::date not in (select dia from {{ ref('qualidade') }})
