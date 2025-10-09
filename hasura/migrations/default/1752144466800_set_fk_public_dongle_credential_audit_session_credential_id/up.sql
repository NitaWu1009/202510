alter table "public"."dongle_credential_audit_session"
  add constraint "dongle_credential_audit_session_credential_id_fkey"
  foreign key ("credential_id")
  references "public"."dongle_credential"
  ("id") on update cascade on delete cascade;
