comment on column "public"."audits"."is_active" is E'是否縮排';
alter table "public"."audits" rename column "is_active" to "is_indent";
