comment on column "public"."audits"."code" is E'起始文字';
alter table "public"."audits" rename column "code" to "init_content";
