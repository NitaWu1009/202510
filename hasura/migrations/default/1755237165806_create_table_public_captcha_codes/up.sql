CREATE TABLE "public"."captcha_codes" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "text" varchar NOT NULL, "created_at" timestamptz NOT NULL DEFAULT now(), "expire_at" timestamptz NOT NULL, "is_used" boolean NOT NULL DEFAULT false, PRIMARY KEY ("id") );COMMENT ON TABLE "public"."captcha_codes" IS E'captcha 驗證';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
