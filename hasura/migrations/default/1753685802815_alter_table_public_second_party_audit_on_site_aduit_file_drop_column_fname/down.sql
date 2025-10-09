comment on column "public"."second_party_audit_on_site_aduit_file"."fname" is E'第二方實地稽核報告';
alter table "public"."second_party_audit_on_site_aduit_file" alter column "fname" drop not null;
alter table "public"."second_party_audit_on_site_aduit_file" add column "fname" _text;
