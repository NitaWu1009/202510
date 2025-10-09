comment on column "public"."next_observers"."certificates" is E'下一位觀察員表，用於記錄下一位觀察員的相關資訊';
alter table "public"."next_observers" alter column "certificates" drop not null;
alter table "public"."next_observers" add column "certificates" text;
