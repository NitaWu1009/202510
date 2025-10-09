alter table "public"."second_party_audit_report_management"
  add constraint "second_party_audit_report_management_second_party_audit_repo"
  foreign key ("second_party_audit_report_id")
  references "public"."second_party_audit_report"
  ("id") on update restrict on delete restrict;
