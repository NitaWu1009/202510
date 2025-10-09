-- Create clothes_size table
CREATE TABLE "public"."clothes_size" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(), 
    "created_at" timestamptz NOT NULL DEFAULT now(), 
    "updated_at" timestamptz NOT NULL DEFAULT now(), 
    "size" text NOT NULL,
    PRIMARY KEY ("id")
);
COMMENT ON TABLE "public"."clothes_size" IS E'觀察員衣服尺寸';

-- Create observer_train_status table
CREATE TABLE "public"."observer_train_status" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(), 
    "created_at" timestamptz NOT NULL DEFAULT now(), 
    "updated_at" timestamptz NOT NULL DEFAULT now(), 
    "value" text NOT NULL,
    PRIMARY KEY ("id")
);
COMMENT ON TABLE "public"."observer_train_status" IS E'觀察員培訓狀態';

-- Create observer table
CREATE TABLE "public"."observer" (
    "id" uuid NOT NULL DEFAULT gen_random_uuid(), 
    "created_at" timestamptz NOT NULL DEFAULT now(), 
    "updated_at" timestamptz NOT NULL DEFAULT now(), 
    "authority_id" uuid NOT NULL,
    "name" text NOT NULL,
    "job_title" text NOT NULL,
    "phone_number" character(20),
    "mobile_number" character(20),
    "email" varchar(255) NOT NULL,
    "dimension_id" uuid NOT NULL,
    "division" text,
    "plate" text,
    "diet_type_id" uuid NOT NULL,
    "clothes_size_id" uuid NOT NULL,
    "observer_train_status_id" uuid NOT NULL,
    "begin_year" text NOT NULL,
    "is_educated" boolean NOT NULL,
    "comments" text,
    "special_feedback" text,
    "is_deleted" boolean NOT NULL DEFAULT false,
    "deleted_at" timestamptz,
    PRIMARY KEY ("id"),
    FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY ("dimension_id") REFERENCES "public"."phrases"("id") ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY ("diet_type_id") REFERENCES "public"."phrases"("id") ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY ("clothes_size_id") REFERENCES "public"."clothes_size"("id") ON UPDATE RESTRICT ON DELETE RESTRICT,
    FOREIGN KEY ("observer_train_status_id") REFERENCES "public"."observer_train_status"("id") ON UPDATE RESTRICT ON DELETE RESTRICT
);
COMMENT ON TABLE "public"."observer" IS E'觀察員';

-- Add triggers for updated_at timestamps
CREATE TRIGGER "set_public_clothes_size_updated_at"
BEFORE UPDATE ON "public"."clothes_size"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_clothes_size_updated_at" ON "public"."clothes_size"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';

CREATE TRIGGER "set_public_observer_train_status_updated_at"
BEFORE UPDATE ON "public"."observer_train_status"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_observer_train_status_updated_at" ON "public"."observer_train_status"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';

CREATE TRIGGER "set_public_observer_updated_at"
BEFORE UPDATE ON "public"."observer"
FOR EACH ROW
EXECUTE PROCEDURE "public"."set_current_timestamp_updated_at"();
COMMENT ON TRIGGER "set_public_observer_updated_at" ON "public"."observer"
IS 'trigger to set value of column "updated_at" to current timestamp on row update';

-- Insert default values for clothes_size
INSERT INTO "public"."clothes_size" ("size") VALUES
('S'),
('M'),
('L'),
('XL'),
('2XL'),
('3XL'),
('4XL'),
('5XL'),
('6XL');

-- Insert default values for observer_train_status
INSERT INTO "public"."observer_train_status" ("value") VALUES
('見習'),
('實習'),
('完訓'),
('未通過');