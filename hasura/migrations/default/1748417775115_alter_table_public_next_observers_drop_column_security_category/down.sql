comment on column "public"."next_observers"."security_category" is E'下一位觀察員表，用於記錄下一位觀察員的相關資訊';
alter table "public"."next_observers" alter column "security_category" drop not null;
alter table "public"."next_observers" add column "security_category" text;
