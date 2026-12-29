-- Área de chegada, sem nenhuma regra: aceita o que vier.
drop schema if exists chegada cascade;
drop schema if exists analise cascade;
create schema chegada;
create schema analise;
create unlogged table chegada.compensacoes (distribuidora text, conjunto int, nome text, indicador text, ano int, periodo int, valor numeric);
create unlogged table chegada.indicadores  (like chegada.compensacoes);

-- Modelo em estrela.
create table analise.distribuidora (id int generated always as identity primary key, sigla text not null unique, concessionaria boolean not null default false);
create table analise.conjunto (conjunto int primary key, distribuidora int not null references analise.distribuidora, nome text not null);
create table analise.tipo (indicador text primary key, medida text not null check (medida in ('valor', 'quantidade')), tensao text not null check (tensao in ('alta', 'média', 'baixa')),
                           area text, motivo text not null check (motivo in ('limite do mês', 'limite do trimestre', 'limite do ano', 'dia crítico', 'emergência')), quem text not null);
create table analise.compensacao (conjunto int not null references analise.conjunto, indicador text not null references analise.tipo, ano int not null, periodo int not null check (periodo between 1 and 12),
                                  valor numeric not null check (valor > 0), primary key (conjunto, indicador, ano, periodo));
create table analise.semluz (conjunto int not null, ano int not null, mes int not null, consumidores numeric not null, horasdec numeric not null, horasfora numeric not null, primary key (conjunto, ano, mes));
