-- Add the train_status_updated_at column to the observer table with default value
ALTER TABLE "public"."observer" ADD COLUMN "train_status_updated_at" timestamptz NOT NULL DEFAULT now();

-- Create a trigger function to update train_status_updated_at when observer_train_status_id changes
CREATE OR REPLACE FUNCTION update_observer_train_status_timestamp()
RETURNS TRIGGER AS $$
BEGIN
  IF (OLD.observer_train_status_id IS DISTINCT FROM NEW.observer_train_status_id) THEN
    NEW.train_status_updated_at = now();
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create the trigger on the observer table
CREATE TRIGGER set_observer_train_status_timestamp
BEFORE UPDATE ON "public"."observer"
FOR EACH ROW
EXECUTE FUNCTION update_observer_train_status_timestamp();