\set ON_ERROR_STOP on
\getenv reader READER_PASSWORD
\getenv engineer ETL_PASSWORD
\getenv scheduler SCHEDULER_PASSWORD
select 'create role g26_read login' where not exists (select from pg_roles where rolname='g26_read') \gexec
select 'create role g26_load login' where not exists (select from pg_roles where rolname='g26_load') \gexec
select 'create role g26_air login' where not exists (select from pg_roles where rolname='g26_air') \gexec
alter role g26_read password :'reader';
alter role g26_load password :'engineer';
alter role g26_air password :'scheduler';
select 'create database orchestration owner g26_air' where not exists (select from pg_database where datname='orchestration') \gexec
revoke connect on database orchestration from public;
revoke all on database logistics from public;
grant connect on database logistics to g26_read,g26_load;
grant temporary on database logistics to g26_load;
create extension if not exists vector;
revoke create on schema public from public;
create schema if not exists silver authorization g26_load;
create schema if not exists gold authorization g26_load;
revoke all on schema silver from public, g26_read;
grant usage on schema gold to g26_read;
grant select on all tables in schema gold to g26_read;
alter default privileges for role g26_load in schema gold grant select on tables to g26_read;
alter role g26_read set default_transaction_read_only=on;
