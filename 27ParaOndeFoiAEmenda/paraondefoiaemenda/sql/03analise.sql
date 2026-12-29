-- 1. O que aconteceu com cada real reservado, por ano da emenda.
create table emenda.ritmo as
select ano, round(sum(empenhado) / 1e9, 2) as empenhado, round(sum(pago) / 1e9, 2) as "pago no ano", round(sum(pago_depois) / 1e9, 2) as "pago depois", round(sum(cancelado) / 1e9, 2) as cancelado,
       round(sum(empenhado - pago - pago_depois - cancelado) / 1e9, 2) as pendente, round(100 * sum(pago) / sum(empenhado), 1) as "no ano (%)", round(100 * sum(pago + pago_depois) / sum(empenhado), 1) as "ate hoje (%)"
from chegada.emendas where ano >= 2016 group by 1 order by 1;

-- 2. Para quem o dinheiro foi, por ano do pagamento.
create table emenda.destinos as
select r.ano, d.destino, round(sum(r.valor) / 1e9, 3) as "R$ bi", round(100 * sum(r.valor) / sum(sum(r.valor)) over (partition by r.ano), 1) as "parte (%)"
from emenda.recebimento r join emenda.destino d using (destino) where r.mes >= '2016-01-01' group by 1, 2, d.ordem order by 1, d.ordem;

-- 3. O mês em que o banco sumiu da lista.
create table emenda.virada as
select mes, round(sum(valor) / 1e6, 1) as "R$ mi", round(coalesce(sum(valor) filter (where destino = 'Banco intermediário'), 0) / 1e6, 1) as "banco (R$ mi)"
from emenda.recebimento where mes >= '2023-01-01' group by 1 order by 1;

-- 4. Quando paga: parte do ano em cada mês e o acumulado.
create table emenda.calendario as
select ano, numero as mes, round(sum(valor) / 1e9, 2) as "R$ bi", round(100 * sum(sum(valor)) over (partition by ano order by numero) / sum(sum(valor)) over (partition by ano), 1) as "acumulado (%)"
from emenda.recebimento where mes >= '2019-01-01' group by 1, 2 order by 1, 2;

-- 5. Valor por morador nos estados. Antes de agosto de 2024 o banco leva quase tudo para o DF, então os períodos não se comparam.
create table emenda.porestado as
with p as (
    select uf, case when mes >= '2025-01-01' then 'depois' else 'antes' end as periodo, sum(valor) as valor
    from emenda.recebimento where uf is not null and (mes >= '2025-01-01' or mes between '2022-01-01' and '2023-12-01') group by 1, 2
), l as (
    select u.uf, g.nome, g.populacao, sum(p.valor) filter (where periodo = 'depois') as depois, sum(p.valor) filter (where periodo = 'antes') as antes
    from emenda.uf u join chegada.populacao g on g.nivel = 'uf' and g.codigo = u.codigo join p using (uf) group by 1, 2, 3
)
select uf, nome, round(depois / 1e6, 1) as "R$ mi 2025 e 2026", round(depois / populacao, 2) as "por morador", rank() over (order by depois / populacao desc) as posicao,
       round(100 * antes / sum(antes) over (), 1) as "parte 2022 e 2023 (%)", round(100 * depois / sum(depois) over (), 1) as "parte 2025 e 2026 (%)"
from l order by 4 desc;

-- 6. Prefeituras do RN em 2025 e 2026. Os nomes diferem no acento, na grafia e em dois municípios que mudaram de nome.
create table emenda.potiguar as
with limpo as (
    select translate(upper(case municipio_rn when 'ASSÚ' then 'AÇU' when 'ASSU' then 'AÇU' when 'AREZ' then 'ARÊS' when 'AUGUSTO SEVERO' then 'CAMPO GRANDE' when 'PRESIDENTE JUSCELINO' then 'SERRA CAIADA' else municipio_rn end), 'ÁÀÂÃÉÊÍÓÔÕÚÇ''-', 'AAAAEEIOOOUC  ') as chave, valor
    from emenda.recebimento where uf = 'RN' and destino = 'Prefeitura' and mes >= '2025-01-01'
), m as (
    select nome, populacao, translate(upper(case nome when 'Assú' then 'Açu' when 'Arez' then 'Arês' else nome end), 'ÁÀÂÃÉÊÍÓÔÕÚÇ''-', 'AAAAEEIOOOUC  ') as chave from chegada.populacao where nivel = 'municipio'
)
select coalesce(m.nome, l.chave) as municipio, m.populacao, round(coalesce(sum(l.valor), 0) / 1e6, 2) as "R$ mi", round(coalesce(sum(l.valor), 0) / m.populacao, 2) as "por morador", rank() over (order by coalesce(sum(l.valor), 0) / m.populacao desc nulls last) as posicao
from m full join limpo l using (chave) group by m.nome, l.chave, m.populacao order by 4 desc nulls last;

-- 7. Destino por tipo de emenda, depois da mudança.
create table emenda.tipos as
select case when grouping(tipo) = 1 then 'Todas' else tipo end as tipo, case when grouping(destino) = 1 then 'Total' else destino end as destino, round(sum(valor) / 1e9, 3) as "R$ bi"
from emenda.recebimento where mes >= '2025-01-01' group by cube (tipo, destino) order by 1, 3 desc;
