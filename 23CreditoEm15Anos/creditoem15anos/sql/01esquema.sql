drop schema if exists chegada cascade;
drop schema if exists credito cascade;
create schema chegada;
create schema credito;
create table chegada.series (codigo int primary key, grupo text not null, publico text not null, nome text not null, medida text not null, unique (grupo, publico, nome, medida));
create table chegada.observacoes (codigo int not null references chegada.series, mes date not null, valor numeric not null, primary key (codigo, mes));
