comment on column "public"."audits"."order" is E'稽核準則';
alter table "public"."audits" alter column "order" drop not null;
alter table "public"."audits" add column "order" int4;
