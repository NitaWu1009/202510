alter table "public"."second_party_audit_improvement_summaries" rename column "target_item_year" to "target_year";
comment on column "public"."second_party_audit_improvement_summaries"."target_year" is NULL;
