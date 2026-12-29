drop schema if exists chegada cascade;
drop schema if exists campanha cascade;
create schema chegada;
create schema campanha;
create table chegada.empresas (id int primary key, plataforma text, uf text, cnae text, abertura date);
create table chegada.cidades (cidade int primary key, uf text);
create table chegada.despesas (candidato int, cidade int, uf text, cargo text, empresa int, segmento text, mes date, valor numeric, itens int);
