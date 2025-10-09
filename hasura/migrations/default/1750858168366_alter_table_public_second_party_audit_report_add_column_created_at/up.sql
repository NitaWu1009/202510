alter table "public"."second_party_audit_report" add column "created_at" timestamptz
 not null default now();
