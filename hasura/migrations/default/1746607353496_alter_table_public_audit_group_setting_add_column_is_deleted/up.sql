alter table "public"."audit_group_setting" add column "is_deleted" boolean
 not null default 'false';
