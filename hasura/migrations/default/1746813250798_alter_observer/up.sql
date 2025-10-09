-- Alter column types
ALTER TABLE "public"."observer" ALTER COLUMN "phone_number" TYPE varchar(20);
ALTER TABLE "public"."observer" ALTER COLUMN "mobile_number" TYPE varchar(20);
ALTER TABLE "public"."observer" ALTER COLUMN "division" TYPE varchar(255);
ALTER TABLE "public"."observer" ALTER COLUMN "plate" TYPE varchar(255);
ALTER TABLE "public"."observer" ALTER COLUMN "begin_year" TYPE varchar(10);

-- Change required columns
ALTER TABLE "public"."observer" ALTER COLUMN "authority_id" SET NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "name" SET NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "job_title" SET NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "phone_number" SET NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "email" SET NOT NULL;

-- Change not required columns
ALTER TABLE "public"."observer" ALTER COLUMN "dimension_id" DROP NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "diet_type_id" DROP NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "clothes_size_id" DROP NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "observer_train_status_id" DROP NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "begin_year" DROP NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "is_educated" DROP NOT NULL;
ALTER TABLE "public"."observer" ALTER COLUMN "is_deleted" SET DEFAULT false;