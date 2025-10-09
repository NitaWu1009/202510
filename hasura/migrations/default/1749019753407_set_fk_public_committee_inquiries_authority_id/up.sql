alter table "public"."committee_inquiries"
  add constraint "committee_inquiries_authority_id_fkey"
  foreign key ("authority_id")
  references "public"."authorities"
  ("id") on update restrict on delete restrict;
