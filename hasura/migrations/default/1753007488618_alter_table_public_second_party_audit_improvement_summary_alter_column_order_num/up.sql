alter table "public"."second_party_audit_improvement_summary" alter column "order_num" drop not null;
comment on column "public"."second_party_audit_improvement_summary"."order_num" is E'順序';
