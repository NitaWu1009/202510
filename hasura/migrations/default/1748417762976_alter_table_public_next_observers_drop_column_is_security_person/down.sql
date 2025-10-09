comment on column "public"."next_observers"."is_security_person" is E'下一位觀察員表，用於記錄下一位觀察員的相關資訊';
alter table "public"."next_observers" alter column "is_security_person" set default false;
alter table "public"."next_observers" alter column "is_security_person" drop not null;
alter table "public"."next_observers" add column "is_security_person" bool;
