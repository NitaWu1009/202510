alter table "public"."observer_score"
  add constraint "observer_score_next_observer_id_fkey"
  foreign key ("next_observer_id")
  references "public"."next_observers"
  ("id") on update restrict on delete restrict;
