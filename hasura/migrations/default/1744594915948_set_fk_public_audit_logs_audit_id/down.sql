alter table "public"."audit_logs" drop constraint "audit_logs_audit_id_fkey",
  add constraint "audit_logs_audit_id_fkey"
  foreign key ("audit_id")
  references "public"."audits"
  ("id") on update no action on delete no action;
