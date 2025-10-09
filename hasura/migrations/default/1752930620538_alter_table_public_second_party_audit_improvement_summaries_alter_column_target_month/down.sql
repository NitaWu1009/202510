alter table "public"."second_party_audit_improvement_summaries" rename column "target_item_month" to "target_month";
comment on column "public"."second_party_audit_improvement_summaries"."target_month" is NULL;
