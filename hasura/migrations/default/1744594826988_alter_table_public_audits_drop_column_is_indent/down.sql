comment on column "public"."audits"."is_indent" is E'稽核準則';
alter table "public"."audits" alter column "is_indent" set default false;
alter table "public"."audits" alter column "is_indent" drop not null;
alter table "public"."audits" add column "is_indent" bool;
