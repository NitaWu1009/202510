comment on column "public"."audits"."is_active" is NULL;
ALTER TABLE "public"."audits" ALTER COLUMN "is_active" drop default;
