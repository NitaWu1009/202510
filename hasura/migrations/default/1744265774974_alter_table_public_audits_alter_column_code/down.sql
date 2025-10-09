alter table "public"."audits" rename column "init_content" to "code";
comment on column "public"."audits"."code" is E'條文編號';
