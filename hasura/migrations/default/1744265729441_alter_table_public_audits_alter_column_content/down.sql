alter table "public"."audits" rename column "name" to "content";
comment on column "public"."audits"."content" is E'條文內容';
ALTER TABLE "public"."audits" ALTER COLUMN "content" TYPE text;
