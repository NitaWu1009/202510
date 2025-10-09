comment on column "public"."next_committees"."expertise" is E'下屆稽核委員';
alter table "public"."next_committees" alter column "expertise" drop not null;
alter table "public"."next_committees" add column "expertise" text;
