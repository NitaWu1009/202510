alter table "public"."recommender_inquiries"
  add constraint "recommender_inquiries_pre_observer_id_fkey"
  foreign key ("pre_observer_id")
  references "public"."observer"
  ("id") on update restrict on delete restrict;
