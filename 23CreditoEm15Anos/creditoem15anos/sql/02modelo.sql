-- Uma linha por recorte e mês, com saldo (R$ milhões), taxa (%) e valor em atraso (R$ milhões).
create table credito.carteira as
select s.grupo, s.publico, s.nome, o.mes,
       max(o.valor) filter (where s.medida = 'saldo') as saldo,
       max(o.valor) filter (where s.medida = 'inadimplencia') as taxa
from chegada.observacoes o join chegada.series s using (codigo)
group by 1, 2, 3, 4;
alter table credito.carteira add column atraso numeric generated always as (saldo * taxa / 100) stored;
alter table credito.carteira add primary key (grupo, publico, nome, mes);

-- O saldo do microcrédito e dos outros direcionados não está na API; entram juntos, por diferença entre o total e as partes.
create table credito.modalidade as
with partes as (
    select nome, mes, saldo, atraso from credito.carteira
    where grupo = 'modalidade' and saldo is not null and taxa is not null
), total as (
    select mes, saldo, atraso from credito.carteira where grupo = 'total' and nome = 'Pessoas' and taxa is not null
)
select nome, mes, saldo, atraso, 100 * atraso / saldo as taxa from partes
union all
select 'Demais direcionados', t.mes, t.saldo - sum(p.saldo), t.atraso - sum(p.atraso), 100 * (t.atraso - sum(p.atraso)) / (t.saldo - sum(p.saldo))
from total t join partes p using (mes) group by t.mes, t.saldo, t.atraso;
create unique index on credito.modalidade (nome, mes);
