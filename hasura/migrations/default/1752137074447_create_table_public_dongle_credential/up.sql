CREATE TABLE "public"."dongle_credential" ("id" uuid NOT NULL DEFAULT gen_random_uuid(), "created_at" timestamptz NOT NULL DEFAULT now(), "credential_id" text NOT NULL, "credential_info" jsonb NOT NULL, PRIMARY KEY ("id") );COMMENT ON TABLE "public"."dongle_credential" IS E'Dongle Credential 資訊';
CREATE EXTENSION IF NOT EXISTS pgcrypto;
