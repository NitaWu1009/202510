alter table "public"."inquiry_access_code"
  add constraint "inquiry_access_code_next_committee_session_inquiries_id_fkey"
  foreign key ("next_committee_session_inquiries_id")
  references "public"."next_committee_session_inquiries"
  ("id") on update restrict on delete restrict;
