UPDATE social_engineering_exercise_attachments SET is_deleted = false WHERE is_deleted IS NULL;

alter table "public"."social_engineering_exercise_attachments" alter column "is_deleted" set default 'False';
alter table "public"."social_engineering_exercise_attachments" alter column "is_deleted" set not null;
