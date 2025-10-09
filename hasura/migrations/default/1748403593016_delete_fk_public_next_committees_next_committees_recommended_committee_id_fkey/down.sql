alter table "public"."next_committees"
  add constraint "next_committees_recommended_committee_id_fkey"
  foreign key ("recommended_committee_id")
  references "public"."committee"
  ("id") on update restrict on delete restrict;
