alter table "public"."inquiry_access_code"
  add constraint "inquiry_access_code_recommender_observer_inquiries_id_fkey"
  foreign key ("recommender_observer_inquiries_id")
  references "public"."recommender_inquiries"
  ("id") on update restrict on delete restrict;
