-- O valor divulgado pela ANEEL é o que foi pago a consumidores das concessionárias. A base traz também o que foi pago a geradores e a clientes de cooperativas.
create table analise.oficial as
select ano, round(sum(valor) filter (where medida = 'valor') / 1e6, 1) as "tudo (R$ mi)",
       round(sum(valor) filter (where medida = 'valor' and concessionaria and quem = 'consumidor') / 1e6, 1) as "consumidores (R$ mi)", o.reais as "divulgado (R$ mi)",
       round(100 * (sum(valor) filter (where medida = 'valor' and concessionaria and quem = 'consumidor') / 1e6 / o.reais - 1), 2) as "diferenca (%)",
       round(sum(valor) filter (where medida = 'quantidade' and concessionaria and quem = 'consumidor') / 1e6, 1) as "compensacoes (mi)", o.quantidade as "divulgadas (mi)"
from analise.linha join (values (2024, 1122, 27.3), (2025, 1002, 21.6)) o (ano, reais, quantidade) using (ano)
group by ano, o.reais, o.quantidade order by ano;

create table analise.valorhora as
select ano, round(sum(horasdec + horasfora) / 1e6) as "milhoes de horas", round((select sum(valor) from analise.linha l where l.ano = s.ano and medida = 'valor') / sum(horasdec + horasfora), 2) as "reais por hora"
from analise.semluz s where ano < 2026 group by ano order by ano;
