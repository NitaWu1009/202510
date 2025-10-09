alter table "public"."ict_live_exercise_appeal" alter column "application_date" set not null;
alter table "public"."ict_live_exercise_appeal" alter column "application_date" set default now();
