comment on column "public"."auditor"."status" is E'稽核人員';
alter table "public"."auditor" alter column "status" drop not null;
alter table "public"."auditor" add column "status" bpchar;
