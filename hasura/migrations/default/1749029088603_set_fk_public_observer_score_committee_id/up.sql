alter table "public"."observer_score"
  add constraint "observer_score_committee_id_fkey"
  foreign key ("committee_id")
  references "public"."committee"
  ("id") on update restrict on delete restrict;
