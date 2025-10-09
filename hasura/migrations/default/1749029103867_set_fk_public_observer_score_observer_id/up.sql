alter table "public"."observer_score"
  add constraint "observer_score_observer_id_fkey"
  foreign key ("observer_id")
  references "public"."observer"
  ("id") on update restrict on delete restrict;
