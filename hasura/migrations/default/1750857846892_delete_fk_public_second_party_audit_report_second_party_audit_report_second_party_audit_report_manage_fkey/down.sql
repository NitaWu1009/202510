alter table "public"."second_party_audit_report"
  add constraint "second_party_audit_report_second_party_audit_report_manage_fkey"
  foreign key ("second_party_audit_report_management_id")
  references "public"."second_party_audit_report_management"
  ("id") on update restrict on delete restrict;
