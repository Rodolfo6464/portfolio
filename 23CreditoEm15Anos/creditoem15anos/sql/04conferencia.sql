-- Cada linha compara um número publicado com o mesmo número refeito a partir das partes; vale a maior diferença de todos os meses.
create table credito.conferencia as
with uf as (
    select publico, mes, sum(saldo) as saldo, sum(atraso) as atraso from credito.carteira where grupo = 'estado' group by 1, 2
), reg as (
    select publico, mes, sum(saldo) as saldo, sum(atraso) as atraso from credito.carteira where grupo = 'regiao' group by 1, 2
), livre as (
    select mes, sum(saldo) as saldo, sum(atraso) as atraso from credito.carteira
    where grupo = 'modalidade' and saldo is not null and nome not in ('Rural a taxa de mercado', 'Rural a taxa regulada', 'Imobiliário', 'BNDES') group by 1
), pub as (
    select p.nome, p.mes, p.saldo + e.saldo as saldo, 100 * (p.atraso + e.atraso) / (p.saldo + e.saldo) as taxa, t.saldo as st, t.taxa as tt
    from credito.carteira p join credito.carteira e using (grupo, nome, mes) join credito.carteira t using (grupo, nome, mes)
    where grupo = 'estado' and p.publico = 'pessoas' and e.publico = 'empresas' and t.publico = 'todos' and mes >= '2012-01-01'
)
select 'Saldo do crédito livre a pessoas, somado por modalidade (%)' as conta, round(max(abs(100 * (l.saldo / t.saldo - 1))), 4) as "maior diferenca", count(*) as meses
from livre l join credito.carteira t on t.mes = l.mes and t.nome = 'Pessoas, crédito livre'
union all
select 'Taxa do crédito livre a pessoas, refeita por modalidade (pontos)', round(max(abs(100 * l.atraso / l.saldo - t.taxa)), 4), count(t.taxa)
from livre l join credito.carteira t on t.mes = l.mes and t.nome = 'Pessoas, crédito livre'
union all
select 'Soma dos 27 estados contra as cinco regiões, em saldo (%)', round(max(abs(100 * (u.saldo / r.saldo - 1))), 4), count(distinct u.mes) from uf u join reg r using (publico, mes)
union all
select 'Taxa dos estados, pessoas e empresas contra o total publicado, desde 2012 (pontos)', round(max(abs(taxa - tt)), 4), count(distinct mes) from pub;
