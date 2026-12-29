drop schema if exists chegada cascade;
drop schema if exists emenda cascade;
create schema chegada;
create schema emenda;
create table chegada.emendas (id int, ano int, tipo text, funcao text, empenhado numeric, pago numeric, inscrito numeric, cancelado numeric, pago_depois numeric);
create table chegada.recebimentos (id int, tipo text, mes text, natureza text, pessoa text, uf text, municipio_rn text, linhas int, valor numeric);
create table chegada.populacao (nivel text, codigo int, nome text, populacao int);
