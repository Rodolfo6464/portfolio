-- Segmentos do TSE reunidos em grupos de mercado.
create table campanha.segmento as
select segmento, case
    when segmento ~* 'impulsionamento' then 'Anúncio em rede social'
    when segmento ~* 'impressos|adesivos' then 'Gráfica e adesivos'
    when segmento ~* 'advocat' then 'Advocacia'
    when segmento ~* 'cont[áa]b' then 'Contabilidade'
    when segmento ~* 'rádio, televisão|jingles|páginas na internet|jornais' then 'Produção e comunicação'
    when segmento ~* 'milit[âa]ncia|pessoal' then 'Pessoal e militância'
    when segmento ~* 've[íi]culos|combust|transporte' then 'Carro e combustível'
    when segmento ~* 'pesquisas' then 'Pesquisa eleitoral'
    else 'Outros' end as mercado
from (select distinct segmento from chegada.despesas) s;

create table campanha.compra as
select d.candidato, d.cidade, d.uf, d.cargo, d.empresa, g.mercado, d.mes, d.valor, d.itens, e.plataforma, e.abertura, e.uf as uf_empresa, (d.mes + interval '14 days')::date - e.abertura as dias
from chegada.despesas d join campanha.segmento g using (segmento) left join chegada.empresas e on e.id = d.empresa;
create index on campanha.compra (empresa);
create index on campanha.compra (cidade, cargo);
analyze campanha.compra;
