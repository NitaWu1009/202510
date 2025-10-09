alter table "public"."next_observers" add column "train_status_updated_at" timestamptz
 not null default now();
