create view analise.linha as
select d.sigla as distribuidora, d.concessionaria, j.nome as conjuntonome, c.conjunto, c.ano, c.periodo, t.medida, t.tensao, t.area, t.motivo, t.quem, c.valor
from analise.compensacao c join analise.tipo t using (indicador) join analise.conjunto j using (conjunto) join analise.distribuidora d on d.id = j.distribuidora;

-- Quanto voltou por ano, e quanto dá por compensação paga.
create table analise.anual as
select ano, round(sum(valor) filter (where medida = 'valor') / 1e6, 1) as milhoes, round(sum(valor) filter (where medida = 'quantidade') / 1e6, 1) as "milhoes de compensacoes",
       round(sum(valor) filter (where medida = 'valor') / sum(valor) filter (where medida = 'quantidade'), 2) as "media por compensacao",
       round(100 * (sum(valor) filter (where medida = 'valor') / lag(sum(valor) filter (where medida = 'valor')) over (order by ano) - 1), 1) as "variacao (%)", max(periodo) as "ultimo mes"
from analise.linha group by ano order by ano;

-- O mesmo problema vale muito mais para quem está em média tensão.
create table analise.perfil as
select tensao, area, round(sum(valor) filter (where medida = 'valor') / 1e6, 1) as milhoes, sum(valor) filter (where medida = 'quantidade')::bigint as compensacoes,
       round(sum(valor) filter (where medida = 'valor') / sum(valor) filter (where medida = 'quantidade'), 2) as "media por compensacao"
from analise.linha where ano = 2025 and quem = 'consumidor' group by tensao, area order by milhoes desc;

-- Quanto volta por hora sem luz, contando também as horas que não entram no DEC.
create table analise.porhora as
with v as (select distribuidora, sum(valor) as reais from analise.linha where ano = 2025 and medida = 'valor' and concessionaria group by 1),
h as (select d.sigla as distribuidora, sum(s.horasdec) as dec, sum(s.horasfora) as fora, sum(s.consumidores) / 12 as consumidores
      from analise.semluz s join analise.conjunto j using (conjunto) join analise.distribuidora d on d.id = j.distribuidora where s.ano = 2025 group by 1)
select distribuidora, round(consumidores)::bigint as consumidores, round(reais / 1e6, 1) as milhoes, round(reais / consumidores, 2) as "por consumidor", round((dec + fora) / consumidores, 1) as "horas sem luz",
       round(reais / dec, 3) as "por hora do dec", round(reais / (dec + fora), 3) as "por hora total", rank() over (order by reais / (dec + fora) desc) as posicao
from v join h using (distribuidora) order by "por hora total" desc;

-- Emergência: compensação que não existia antes de 2026.
create table analise.emergencia as
select distribuidora, round(sum(valor) filter (where medida = 'valor') / 1e6, 2) as milhoes, sum(valor) filter (where medida = 'quantidade')::bigint as compensacoes,
       round(sum(valor) filter (where medida = 'valor') / nullif(sum(valor) filter (where medida = 'quantidade'), 0), 2) as media,
       round(100 * sum(valor) filter (where medida = 'valor') / sum(sum(valor) filter (where medida = 'valor')) over (), 1) as "parte (%)"
from analise.linha where motivo = 'emergência' group by 1 order by 2 desc nulls last;

-- Mês a mês, com média móvel de 12 meses e a parte da emergência.
create table analise.mensal as
select ano, periodo as mes, round(sum(valor) / 1e6, 1) as milhoes, round(coalesce(sum(valor) filter (where motivo = 'emergência'), 0) / 1e6, 1) as emergencia,
       round(avg(sum(valor)) over (order by ano, periodo rows 11 preceding) / 1e6, 1) as "media de 12 meses"
from analise.linha where medida = 'valor' and ano >= 2023 group by 1, 2 order by 1, 2;

-- Conjuntos que ficam entre os 10% que mais devolvem por consumidor, três anos seguidos.
create table analise.reincidentes as
with a as (select l.conjunto, l.ano, sum(l.valor) as reais, max(s.c) as consumidores from analise.linha l
           join (select conjunto, ano, avg(consumidores) as c from analise.semluz group by 1, 2 having count(*) = 12) s using (conjunto, ano)
           where l.medida = 'valor' and l.ano between 2023 and 2025 and s.c >= 1000 group by 1, 2),
f as (select *, ntile(10) over (partition by ano order by reais / consumidores desc) as faixa from a)
select d.sigla as distribuidora, j.nome, round(avg(consumidores))::bigint as consumidores, round(sum(reais) / 1e6, 2) as milhoes, round(sum(reais) / avg(consumidores) / 3, 2) as "por consumidor e ano"
from f join analise.conjunto j using (conjunto) join analise.distribuidora d on d.id = j.distribuidora
where faixa = 1 group by 1, 2, f.conjunto having count(*) = 3 order by 5 desc, 2;

-- Quantos conjuntos bastam para somar metade do dinheiro de 2025?
create table analise.concentracao as
with a as (select conjunto, sum(valor) as reais from analise.linha where ano = 2025 and medida = 'valor' group by 1),
b as (select *, sum(reais) over (order by reais desc, conjunto) / sum(reais) over () as acumulado, row_number() over (order by reais desc, conjunto) as n, count(*) over () as total from a)
select min(n) filter (where acumulado >= 0.5) as metade, max(total) as conjuntos, round(100.0 * min(n) filter (where acumulado >= 0.5) / max(total), 1) as "parte (%)" from b;

create table analise.potiguar as
select ano, round(sum(valor) filter (where medida = 'valor') / 1e6, 2) as milhoes, sum(valor) filter (where medida = 'quantidade')::bigint as compensacoes
from analise.linha where distribuidora = 'COSERN' group by 1 order by 1;

-- Consulta pronta: select * from analise.devolucao('COSERN', 2025);
create function analise.devolucao(d text, a int) returns table (conjunto text, reais numeric, compensacoes numeric, media numeric) language sql stable as $$
    select conjuntonome, sum(valor) filter (where medida = 'valor'), sum(valor) filter (where medida = 'quantidade'),
           round(sum(valor) filter (where medida = 'valor') / nullif(sum(valor) filter (where medida = 'quantidade'), 0), 2)
    from analise.linha where distribuidora = d and ano = a group by 1 order by 2 desc nulls last
$$;
