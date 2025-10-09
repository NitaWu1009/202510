alter table "public"."ict_live_exercise_appeal" add column "created_at" timestamptz
 not null default now();
