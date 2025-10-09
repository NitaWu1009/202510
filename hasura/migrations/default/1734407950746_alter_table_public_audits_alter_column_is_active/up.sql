alter table "public"."audits" alter column "is_active" set default 'true';
comment on column "public"."audits"."is_active" is E'是否啟用';
