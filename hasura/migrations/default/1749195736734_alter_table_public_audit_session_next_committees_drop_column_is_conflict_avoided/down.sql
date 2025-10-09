alter table "public"."audit_session_next_committees" alter column "is_conflict_avoided" set default false;
alter table "public"."audit_session_next_committees" alter column "is_conflict_avoided" drop not null;
alter table "public"."audit_session_next_committees" add column "is_conflict_avoided" bool;
