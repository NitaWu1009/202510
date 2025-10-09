alter table "public"."recommender_next_committees"
  add constraint "recommender_next_committees_authority_id_fkey"
  foreign key ("authority_id")
  references "public"."authorities"
  ("id") on update restrict on delete restrict;
