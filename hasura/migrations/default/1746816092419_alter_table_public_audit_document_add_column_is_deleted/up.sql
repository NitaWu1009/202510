alter table "public"."audit_document" add column "is_deleted" boolean
 not null default 'false';
