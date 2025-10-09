ALTER TABLE "public"."second_party_audit_on_site_aduit_file" ALTER COLUMN "title" TYPE varchar[];
comment on column "public"."second_party_audit_on_site_aduit_file"."title" is E'檔案標題列表';
