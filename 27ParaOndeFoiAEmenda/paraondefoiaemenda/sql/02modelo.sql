create table emenda.destino (ordem int, destino text primary key);
insert into emenda.destino values (1, 'Prefeitura'), (2, 'Governo estadual'), (3, 'Entidade sem fins lucrativos'), (4, 'Empresa'), (5, 'Banco intermediário'), (6, 'Governo federal e outros');

-- Um banco que recebe a ordem de pagamento não é o destino do dinheiro.
create table emenda.recebimento as
select id, tipo, to_date(mes, 'YYYYMM') as mes, left(mes, 4)::int as ano, right(mes, 2)::int as numero, uf, municipio_rn, valor,
       case when natureza in ('Banco do Brasil', 'Caixa') then 'Banco intermediário'
            when natureza ~* 'munic[ií]p' and natureza !~* 'estadual' then 'Prefeitura'
            when natureza ~* 'estadual|estado ou' then 'Governo estadual'
            when natureza ~* 'associação privada|fundação privada|serviço social|organização (social|religiosa)|entidade sindical' then 'Entidade sem fins lucrativos'
            when natureza ~* 'sociedade|empres|cooperativa|estabelecimento' then 'Empresa'
            else 'Governo federal e outros' end as destino
from chegada.recebimentos;
create index on emenda.recebimento (mes);
create index on emenda.recebimento (id);

create table emenda.uf (codigo int primary key, uf text unique not null);
insert into emenda.uf values (11,'RO'),(12,'AC'),(13,'AM'),(14,'RR'),(15,'PA'),(16,'AP'),(17,'TO'),(21,'MA'),(22,'PI'),(23,'CE'),(24,'RN'),(25,'PB'),(26,'PE'),(27,'AL'),(28,'SE'),(29,'BA'),(31,'MG'),(32,'ES'),(33,'RJ'),(35,'SP'),(41,'PR'),(42,'SC'),(43,'RS'),(50,'MS'),(51,'MT'),(52,'GO'),(53,'DF');
