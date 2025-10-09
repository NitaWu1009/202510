alter table "public"."second_party_audit_report_management"
  add constraint "second_party_audit_report_management_authority_id_fkey"
  foreign key ("authority_id")
  references "public"."authorities"
  ("id") on update restrict on delete restrict;
