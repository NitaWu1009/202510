ALTER TABLE "public"."audits" ALTER COLUMN "content" TYPE varchar;
comment on column "public"."audits"."content" is E'名稱';
alter table "public"."audits" rename column "content" to "name";
