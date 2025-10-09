alter table "public"."audits" rename column "is_indent" to "is_active";
comment on column "public"."audits"."is_active" is E'是否啟用';
