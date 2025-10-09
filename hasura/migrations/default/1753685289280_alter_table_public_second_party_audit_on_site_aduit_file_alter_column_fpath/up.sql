ALTER TABLE "public"."second_party_audit_on_site_aduit_file" ALTER COLUMN "fpath" TYPE text[];
comment on column "public"."second_party_audit_on_site_aduit_file"."fpath" is E'檔案路徑列表';
