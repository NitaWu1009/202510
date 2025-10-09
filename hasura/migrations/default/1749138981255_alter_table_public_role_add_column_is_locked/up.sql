alter table "public"."role" add column "is_locked" boolean
 not null default 'false';
