comment on column "public"."second_party_audit_improvement_summaries"."target_month" is E'月前完成其餘項';
alter table "public"."second_party_audit_improvement_summaries" rename column "target_month" to "target_item_month";
