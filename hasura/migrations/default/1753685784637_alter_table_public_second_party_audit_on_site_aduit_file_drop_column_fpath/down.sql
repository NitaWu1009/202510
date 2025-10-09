comment on column "public"."second_party_audit_on_site_aduit_file"."fpath" is E'第二方實地稽核報告';
alter table "public"."second_party_audit_on_site_aduit_file" alter column "fpath" drop not null;
alter table "public"."second_party_audit_on_site_aduit_file" add column "fpath" _text;
