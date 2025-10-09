comment on column "public"."second_party_audit_improvement_summaries"."note" is E'稽核報告及改善期程';
alter table "public"."second_party_audit_improvement_summaries" alter column "note" drop not null;
alter table "public"."second_party_audit_improvement_summaries" add column "note" text;
