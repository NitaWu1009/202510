ALTER TABLE "public"."ict_live_exercise_appeal" ALTER COLUMN "application_date" drop default;
alter table "public"."ict_live_exercise_appeal" alter column "application_date" drop not null;
