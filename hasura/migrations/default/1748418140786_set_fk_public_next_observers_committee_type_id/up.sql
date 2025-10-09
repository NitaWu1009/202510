alter table "public"."next_observers"
  add constraint "next_observers_committee_type_id_fkey"
  foreign key ("committee_type_id")
  references "public"."phrases"
  ("id") on update restrict on delete restrict;
