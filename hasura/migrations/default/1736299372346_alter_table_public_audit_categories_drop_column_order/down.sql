comment on column "public"."audit_categories"."order" is E'稽核準則-類型(第一層)、篇(第二層)、章(第三層)';
alter table "public"."audit_categories" alter column "order" drop not null;
alter table "public"."audit_categories" add column "order" int4;
