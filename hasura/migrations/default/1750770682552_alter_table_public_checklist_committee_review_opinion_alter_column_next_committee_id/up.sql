comment on column "public"."checklist_committee_review_opinion"."next_committee_id" is E'書審人員id';
alter table "public"."checklist_committee_review_opinion" rename column "next_committee_id" to "user_id";
