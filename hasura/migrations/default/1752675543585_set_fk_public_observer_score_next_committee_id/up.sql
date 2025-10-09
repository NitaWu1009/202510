alter table "public"."observer_score"
  add constraint "observer_score_next_committee_id_fkey"
  foreign key ("next_committee_id")
  references "public"."next_committees"
  ("id") on update restrict on delete restrict;
