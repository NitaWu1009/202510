comment on column "public"."second_party_audit_on_site_aduit_file"."title" is E'第二方實地稽核報告';
alter table "public"."second_party_audit_on_site_aduit_file" alter column "title" drop not null;
alter table "public"."second_party_audit_on_site_aduit_file" add column "title" _varchar;
