alter table "public"."next_committees"
  add constraint "next_committees_committee_inquiry_id_fkey"
  foreign key ("committee_inquiry_id")
  references "public"."committee_inquiries"
  ("id") on update restrict on delete restrict;
