-- Drop index 
DROP INDEX IF EXISTS "public"."idx_next_observer_attachment_next_observers_id";

-- Restore original comment
COMMENT ON TABLE "public"."next_observer_attachment" 
    IS E'觀察員的附件檔案（如個資同意書、保密切結書）';

-- Rename trigger back to original
ALTER TRIGGER "set_public_next_observer_attachment_updated_at" 
    ON "public"."next_observer_attachment" 
    RENAME TO "set_public_observer_attachment_updated_at";

-- Drop new FK constraint
ALTER TABLE "public"."next_observer_attachment" 
    DROP CONSTRAINT IF EXISTS "next_observer_attachment_next_observers_id_fkey";

-- Rename column back to observer_id
ALTER TABLE "public"."next_observer_attachment" RENAME COLUMN "next_observers_id" TO "observer_id";

-- Add original FK constraint back
ALTER TABLE "public"."next_observer_attachment" 
    ADD CONSTRAINT "observer_attachment_observer_id_fkey" 
    FOREIGN KEY ("observer_id") 
    REFERENCES "public"."observer"("id") 
    ON UPDATE RESTRICT ON DELETE CASCADE;

-- Rename table back to original name
ALTER TABLE "public"."next_observer_attachment" RENAME TO "observer_attachment";
