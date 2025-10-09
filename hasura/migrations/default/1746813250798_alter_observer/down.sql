-- Restore column types
ALTER TABLE "public"."observer" ALTER COLUMN "phone_number" TYPE character(20);
ALTER TABLE "public"."observer" ALTER COLUMN "mobile_number" TYPE character(20);
ALTER TABLE "public"."observer" ALTER COLUMN "division" TYPE text;
ALTER TABLE "public"."observer" ALTER COLUMN "plate" TYPE text;
ALTER TABLE "public"."observer" ALTER COLUMN "begin_year" TYPE text;

-- Restore required columns
ALTER TABLE "public"."observer" ALTER COLUMN "dimension_id" SET NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "diet_type_id" SET NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "clothes_size_id" SET NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "observer_train_status_id" SET NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "begin_year" SET NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "is_educated" SET NOT NULL;