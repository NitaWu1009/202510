alter table "public"."second_party_audit_improvement_summary" alter column "improvement_items" drop not null;
comment on column "public"."second_party_audit_improvement_summary"."improvement_items" is E'待改善事項';
