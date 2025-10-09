ALTER TABLE "public"."second_party_audit_on_site_aduit_file" ALTER COLUMN "fname" TYPE text[];
comment on column "public"."second_party_audit_on_site_aduit_file"."fname" is E'檔案名稱列表';
