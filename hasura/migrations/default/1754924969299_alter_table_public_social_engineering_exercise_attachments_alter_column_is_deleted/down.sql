alter table "public"."social_engineering_exercise_attachments" alter column "is_deleted" drop not null;
ALTER TABLE "public"."social_engineering_exercise_attachments" ALTER COLUMN "is_deleted" drop default;
