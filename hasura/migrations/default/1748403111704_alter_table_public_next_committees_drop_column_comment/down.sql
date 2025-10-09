comment on column "public"."next_committees"."comment" is E'下屆稽核委員';
alter table "public"."next_committees" alter column "comment" drop not null;
alter table "public"."next_committees" add column "comment" text;
