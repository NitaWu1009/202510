-- Drop the observer table first (because of foreign key constraints)
DROP TABLE IF EXISTS "public"."observer";

-- Drop the reference tables
DROP TABLE IF EXISTS "public"."observer_train_status";
DROP TABLE IF EXISTS "public"."clothes_size";