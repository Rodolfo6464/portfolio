-- Os dois arquivos do Portal contam o mesmo dinheiro? Pago no resumo da emenda contra recebido pelos favorecidos.
create table emenda.conferencia as
with a as (select id, ano, sum(pago + pago_depois) as pago from chegada.emendas where id is not null group by 1, 2),
     b as (select id, sum(valor) as recebido from emenda.recebimento where id is not null group by 1)
select ano, count(*) as emendas, count(*) filter (where abs(pago - coalesce(recebido, 0)) < 1) as iguais, round(sum(pago) / 1e9, 2) as "pago (R$ bi)", round(sum(recebido) / 1e9, 2) as "recebido (R$ bi)", round(100 * (sum(recebido) / sum(pago) - 1), 1) as "diferenca (%)"
from a left join b using (id) where ano >= 2016 group by 1 order by 1;
