alter table "public"."checklist_topic"
  add constraint "checklist_topic_dimension_id_fkey"
  foreign key ("dimension_id")
  references "public"."phrases"
  ("id") on update no action on delete no action;
