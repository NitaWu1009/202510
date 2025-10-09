-- Create observer_attachment table
CREATE TABLE "public"."observer_attachment" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(),
    "created_at" timestamptz NOT NULL DEFAULT now(),
    "updated_at" timestamptz NOT NULL DEFAULT now(),
    "observer_id" uuid NOT NULL,
    "filename" text NOT NULL,
    "filepath" text NOT NULL,
    "type" text NOT NULL,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("observer_id") REFERENCES "public"."observer"("id") ON UPDATE RESTRICT ON DELETE CASCADE
);
COMMENT ON TABLE "public"."observer_attachment" IS E'觀察員的附件檔案（如個資同意書、保密切結書）';

-- Add trigger for updated_at
CREATE TRIGGER "set_public_observer_attachment_updated_at"
BEFORE UPDATE ON "public"."observer_attachment"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_observer_attachment_updated_at" ON "public"."observer_attachment" 
IS 'trigger to set value of column "updated_at" to current timestamp on row update';
