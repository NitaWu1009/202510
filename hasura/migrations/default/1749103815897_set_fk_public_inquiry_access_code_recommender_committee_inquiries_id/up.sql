alter table "public"."inquiry_access_code"
  add constraint "inquiry_access_code_recommender_committee_inquiries_id_fkey"
  foreign key ("recommender_committee_inquiries_id")
  references "public"."committee_inquiries"
  ("id") on update restrict on delete restrict;
