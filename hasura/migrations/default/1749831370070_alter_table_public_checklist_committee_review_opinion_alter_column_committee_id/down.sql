alter table "public"."checklist_committee_review_opinion" rename column "next_committee_id" to "committee_id";
comment on column "public"."checklist_committee_review_opinion"."committee_id" is NULL;
