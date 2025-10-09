comment on column "public"."checklist_committee_review_opinion"."filled_status" is E'行前通知-稽核委員書審意見';
alter table "public"."checklist_committee_review_opinion" alter column "filled_status" set default false;
alter table "public"."checklist_committee_review_opinion" alter column "filled_status" drop not null;
alter table "public"."checklist_committee_review_opinion" add column "filled_status" bool;
