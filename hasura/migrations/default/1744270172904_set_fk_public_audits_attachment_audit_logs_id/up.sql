alter table "public"."audits_attachment"
  add constraint "audits_attachment_audit_logs_id_fkey"
  foreign key ("audit_logs_id")
  references "public"."audit_logs"
  ("id") on update no action on delete cascade;
