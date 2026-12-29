-- 1. Concentração no país: parte das maiores empresas e índice Herfindahl-Hirschman de cada mercado.
create table campanha.concentracao as
with e as (select mercado, empresa, sum(valor) as v from campanha.compra where empresa is not null group by 1, 2),
r as (select *, v / sum(v) over w as parte, row_number() over (partition by mercado order by v desc, empresa) as pos from e window w as (partition by mercado))
select mercado, round(sum(v) / 1e6, 1) as "R$ mi", count(*) as empresas, round(100 * max(parte), 1) as "maior (%)", round(100 * sum(parte) filter (where pos <= 10), 1) as "dez maiores (%)", round(sum(power(parte * 100, 2)), 0) as indice
from r group by 1 order by 6 desc;

-- 2. Concentração na cidade: quanto a maior empresa leva do que os candidatos da cidade gastam naquele mercado.
create table campanha.cidade as
with e as (select mercado, cidade, empresa, sum(valor) as v, count(distinct candidato) as c from campanha.compra where empresa is not null and mercado in ('Gráfica e adesivos', 'Advocacia', 'Contabilidade', 'Produção e comunicação', 'Carro e combustível') group by 1, 2, 3),
c as (select mercado, cidade, count(*) as n, max(v) / sum(v) as maior from e group by 1, 2),
q as (select mercado, cidade, count(distinct candidato) as candidatos from campanha.compra where empresa is not null group by 1, 2)
select mercado, count(*) as cidades, round((percentile_cont(0.5) within group (order by n))::numeric, 0) as "empresas na cidade do meio", round((100 * percentile_cont(0.5) within group (order by maior))::numeric, 1) as "parte da maior (%)", round(100.0 * avg((maior > 0.5)::int), 1) as "cidades com maioria em uma (%)"
from c join q using (mercado, cidade) where candidatos >= 10 group by 1 order by 4 desc;

-- 3. Anúncio em rede social: plataforma e intermediários de pagamento.
create table campanha.plataforma as
select coalesce(plataforma, case when empresa is null then 'Pessoa física' else 'Outras empresas' end) as quem, round(sum(valor) / 1e6, 1) as "R$ mi", round(100 * sum(valor) / sum(sum(valor)) over (), 1) as "parte (%)", count(distinct candidato) as candidatos
from campanha.compra where mercado = 'Anúncio em rede social' group by 1 order by 2 desc;

-- 4. Idade da empresa no mês da venda.
create table campanha.idade as
select mercado, case when dias < 90 then '1. menos de 3 meses' when dias < 365 then '2. de 3 a 12 meses' when dias < 1826 then '3. de 1 a 5 anos' else '4. mais de 5 anos' end as idade,
       round(sum(valor) / 1e6, 2) as "R$ mi", round(100 * sum(valor) / sum(sum(valor)) over (partition by mercado), 2) as "parte (%)", count(distinct empresa) as empresas
from campanha.compra where abertura is not null and plataforma is null group by 1, 2
union all
select 'Todos', case when dias < 90 then '1. menos de 3 meses' when dias < 365 then '2. de 3 a 12 meses' when dias < 1826 then '3. de 1 a 5 anos' else '4. mais de 5 anos' end, round(sum(valor) / 1e6, 2), round(100 * sum(valor) / sum(sum(valor)) over (), 2), count(distinct empresa)
from campanha.compra where abertura is not null and plataforma is null group by 2 order by 1, 2;

-- 5. Mês de abertura das empresas que venderam para campanhas.
create table campanha.abertura as
select date_trunc('month', abertura)::date as mes, count(*) as empresas from chegada.empresas where abertura >= '2022-01-01' and abertura < '2024-11-01' and plataforma is null group by 1 order by 1;

-- 6. Rivais: candidatos a prefeito da mesma cidade que compraram da mesma empresa.
create table campanha.rivais as
with p as (select mercado, cidade, empresa, count(distinct candidato) as c from campanha.compra where cargo = 'Prefeito' and empresa is not null and plataforma is null and mercado in ('Gráfica e adesivos', 'Advocacia', 'Contabilidade', 'Produção e comunicação', 'Carro e combustível') group by 1, 2, 3),
q as (select mercado, cidade, count(distinct candidato) as candidatos from campanha.compra where cargo = 'Prefeito' and empresa is not null and plataforma is null group by 1, 2),
c as (select mercado, cidade, max(c) as juntos from p group by 1, 2)
select mercado, count(*) as cidades, count(*) filter (where juntos >= 2) as "com rivais na mesma empresa", round(100.0 * count(*) filter (where juntos >= 2) / count(*), 1) as "parte (%)"
from c join q using (mercado, cidade) where candidatos >= 2 group by 1 order by 4 desc;

create table campanha.estado as
select uf, round(sum(valor) / 1e6, 1) as "R$ mi", round(100 * sum(valor) filter (where uf_empresa = uf and plataforma is null) / nullif(sum(valor) filter (where uf_empresa is not null and plataforma is null), 0), 1) as "fica no estado (%)", round(100 * sum(valor) filter (where dias < 365 and plataforma is null) / nullif(sum(valor) filter (where abertura is not null and plataforma is null), 0), 1) as "empresas com menos de um ano (%)"
from campanha.compra group by 1 order by 4 desc;

create table campanha.resumo as
select 'gasto total (R$ mi)' as medida, round(sum(valor) / 1e6, 1) as valor from campanha.compra
union all select 'pago a empresas (R$ mi)', round(sum(valor) / 1e6, 1) from campanha.compra where empresa is not null
union all select 'candidatos', count(distinct candidato) from campanha.compra
union all select 'empresas', count(distinct empresa) from campanha.compra
union all select 'cidades', count(distinct cidade) from campanha.compra
union all select 'gasto com empresa sem data de abertura (%)', round(100 * sum(valor) filter (where abertura is null) / sum(valor), 2) from campanha.compra where empresa is not null
union all select 'venda antes da abertura (R$ mi)', round(coalesce(sum(valor) filter (where dias < -30), 0) / 1e6, 2) from campanha.compra;
