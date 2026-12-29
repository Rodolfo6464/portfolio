-- O arquivo da ANEEL traz a maior parte das linhas duas vezes. Mede antes de limpar.
create table analise.repeticao as
select ano, count(*) as linhas, count(distinct (distribuidora, conjunto, indicador, periodo, valor)) as diferentes,
       round(sum(valor) filter (where indicador like 'PG%') / 1e6, 1) as "R$ milhões somando tudo"
from chegada.compensacoes group by ano order by ano;

insert into analise.distribuidora (sigla)
select distinct distribuidora from (select distribuidora from chegada.compensacoes union select distribuidora from chegada.indicadores) d order by 1;

-- O nome do conjunto muda ao longo dos anos: fica o mais recente.
insert into analise.conjunto
select distinct on (c.conjunto) c.conjunto, d.id, c.nome
from (select conjunto, distribuidora, nome, ano, periodo from chegada.compensacoes union all select conjunto, distribuidora, nome, ano, periodo from chegada.indicadores) c
join analise.distribuidora d on d.sigla = c.distribuidora
order by c.conjunto, c.ano desc, c.periodo desc, c.nome;

-- A sigla guarda quatro informações: PG ou QT, UC (consumidor) ou UG (gerador), tensão e área, e o motivo no fim.
insert into analise.tipo
select s, case when left(s, 2) = 'PG' then 'valor' else 'quantidade' end,
       case p[1] when 'AT' then 'alta' when 'MT' then 'média' else 'baixa' end,
       case p[2] when 'NU' then 'rural' when 'U' then 'urbana' end,
       case p[3] when 'DC' then 'dia crítico' when 'DS' then 'emergência' when 'T' then 'limite do trimestre' when 'A' then 'limite do ano' else 'limite do mês' end,
       case when substr(s, 3, 2) = 'UC' then 'consumidor' else 'gerador' end
from (select distinct indicador as s, regexp_match(indicador, '^(?:PG|QT)U[CG](AT|MT|BT)(NU|U)?(DC|DS|T|A)?$') as p from chegada.compensacoes) x;

-- Em poucas chaves há dois valores diferentes, sinal de correção: fica o maior.
insert into analise.compensacao
select conjunto, indicador, ano, periodo, max(valor) from chegada.compensacoes group by 1, 2, 3, 4;

insert into analise.semluz
with u as (select conjunto, indicador, ano, periodo, max(valor) as v from chegada.indicadores group by 1, 2, 3, 4)
select conjunto, ano, periodo, max(v) filter (where indicador = 'NumCon'),
       coalesce(sum(v) filter (where indicador = 'DEC'), 0) * max(v) filter (where indicador = 'NumCon'),
       coalesce(sum(v) filter (where indicador not in ('DEC', 'NumCon')), 0) * max(v) filter (where indicador = 'NumCon')
from u group by 1, 2, 3 having max(v) filter (where indicador = 'NumCon') > 0;

-- As cooperativas ficam fora dos totais divulgados pela ANEEL. Esta é a lista das concessionárias.
update analise.distribuidora d set concessionaria = true
where sigla in ('Âmbar Amazonas', 'Âmbar Roraima', 'CEA', 'CEEE-D', 'CELESC', 'CEMIG-D', 'CHESP', 'COCEL', 'COELBA', 'COOPERALIANÇA', 'COPEL-DIS', 'COSERN', 'CPFL JAGUARI', 'CPFL-PAULISTA', 'CPFL-PIRATINING', 'DCELT', 'DEMEI',
                'DMED', 'EAC', 'EDP ES', 'EDP SP', 'EFLJC', 'EFLUL', 'ELEKTRO', 'ELETROCAR', 'ELETROPAULO', 'ELFSM', 'EMR', 'EMS', 'EMT', 'ENEL CE', 'ENEL RJ', 'EPB', 'EQUATORIAL AL', 'EQUATORIAL GO', 'EQUATORIAL MA',
                'EQUATORIAL PA', 'EQUATORIAL PI', 'ERO', 'ESE', 'ESS', 'ETO', 'HIDROPAN', 'LIGHT SESA', 'MUXENERGIA', 'Neoenergia Brasília', 'Neoenergia PE', 'PACTO ENERGIA PR', 'RGE SUL', 'SULGIPE', 'UHENPAL');

create index on analise.compensacao (ano, periodo);
analyze;
