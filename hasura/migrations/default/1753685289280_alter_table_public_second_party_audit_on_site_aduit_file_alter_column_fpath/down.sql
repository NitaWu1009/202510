comment on column "public"."second_party_audit_on_site_aduit_file"."fpath" is NULL;
ALTER TABLE "public"."second_party_audit_on_site_aduit_file" ALTER COLUMN "fpath" TYPE ARRAY;
