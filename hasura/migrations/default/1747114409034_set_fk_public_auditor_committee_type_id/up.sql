alter table "public"."auditor"
  add constraint "auditor_committee_type_id_fkey"
  foreign key ("committee_type_id")
  references "public"."phrases"
  ("id") on update no action on delete no action;
