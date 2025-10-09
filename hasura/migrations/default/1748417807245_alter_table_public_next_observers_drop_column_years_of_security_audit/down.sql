comment on column "public"."next_observers"."years_of_security_audit" is E'下一位觀察員表，用於記錄下一位觀察員的相關資訊';
alter table "public"."next_observers" alter column "years_of_security_audit" set default 0;
alter table "public"."next_observers" alter column "years_of_security_audit" drop not null;
alter table "public"."next_observers" add column "years_of_security_audit" int4;
