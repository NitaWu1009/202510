-- Drop the trigger
DROP TRIGGER IF EXISTS set_observer_train_status_timestamp ON "public"."observer";

-- Drop the trigger function
DROP FUNCTION IF EXISTS update_observer_train_status_timestamp();

-- Remove the column
ALTER TABLE "public"."observer" DROP COLUMN IF EXISTS "train_status_updated_at";