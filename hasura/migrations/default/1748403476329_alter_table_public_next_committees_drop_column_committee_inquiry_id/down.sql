comment on column "public"."next_committees"."committee_inquiry_id" is E'下屆稽核委員';
alter table "public"."next_committees" alter column "committee_inquiry_id" drop not null;
alter table "public"."next_committees" add column "committee_inquiry_id" uuid;
