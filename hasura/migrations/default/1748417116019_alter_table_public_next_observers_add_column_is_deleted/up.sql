alter table "public"."next_observers" add column "is_deleted" boolean
 not null default 'false';
