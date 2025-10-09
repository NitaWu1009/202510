alter table "public"."checklist_committee_review_opinion" rename column "user_id" to "next_committee_id";
comment on column "public"."checklist_committee_review_opinion"."next_committee_id" is E'next_committee.id';
