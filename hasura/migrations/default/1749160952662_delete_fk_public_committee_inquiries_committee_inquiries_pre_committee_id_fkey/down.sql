alter table "public"."committee_inquiries"
  add constraint "committee_inquiries_pre_committee_id_fkey"
  foreign key ("pre_committee_id")
  references "public"."committee"
  ("id") on update restrict on delete restrict;
