-- Rename observer_attachment table to next_observer_attachment
ALTER TABLE "public"."observer_attachment" RENAME TO "next_observer_attachment";

-- Rename column observer_id to next_observers_id
ALTER TABLE "public"."next_observer_attachment" RENAME COLUMN "observer_id" TO "next_observers_id";

-- Drop existing FK constraint
ALTER TABLE "public"."next_observer_attachment" 
    DROP CONSTRAINT IF EXISTS "observer_attachment_observer_id_fkey";

-- Add new FK constraint to next_observers table
ALTER TABLE "public"."next_observer_attachment" 
    ADD CONSTRAINT "next_observer_attachment_next_observers_id_fkey" 
    FOREIGN KEY ("next_observers_id") 
    REFERENCES "public"."next_observers"("id") 
    ON UPDATE RESTRICT ON DELETE CASCADE;

-- Rename trigger
ALTER TRIGGER "set_public_observer_attachment_updated_at" 
    ON "public"."next_observer_attachment" 
    RENAME TO "set_public_next_observer_attachment_updated_at";

-- Update comment on table
COMMENT ON TABLE "public"."next_observer_attachment" 
    IS E'年度觀察員的附件檔案（如個資同意書、保密切結書）';

-- Create index for next_observers_id
CREATE INDEX IF NOT EXISTS "idx_next_observer_attachment_next_observers_id" 
    ON "public"."next_observer_attachment" ("next_observers_id");
