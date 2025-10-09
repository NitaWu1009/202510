comment on column "public"."second_party_audit_improvement_summary"."improvement_items" is NULL;
alter table "public"."second_party_audit_improvement_summary" alter column "improvement_items" set not null;
