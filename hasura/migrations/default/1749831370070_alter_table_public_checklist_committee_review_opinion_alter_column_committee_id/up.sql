comment on column "public"."checklist_committee_review_opinion"."committee_id" is E'next_committee.id';
alter table "public"."checklist_committee_review_opinion" rename column "committee_id" to "next_committee_id";
