comment on column "public"."next_committees"."recommended_committee_id" is E'下屆稽核委員';
alter table "public"."next_committees" alter column "recommended_committee_id" drop not null;
alter table "public"."next_committees" add column "recommended_committee_id" uuid;
