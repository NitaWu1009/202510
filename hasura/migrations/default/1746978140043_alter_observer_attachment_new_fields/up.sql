-- Add year column to observer_attachment table
ALTER TABLE "public"."observer_attachment" 
ADD COLUMN "audit_year" INT NOT NULL;


-- Comment on updated_at column
COMMENT ON COLUMN "public"."observer_attachment"."updated_at" 
IS '更新時間';

-- Comment on year column
COMMENT ON COLUMN "public"."observer_attachment"."audit_year" 
IS '年份';