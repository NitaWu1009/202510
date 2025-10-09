alter table "public"."authorities"
  add constraint "authorities_infrastructure_id_fkey"
  foreign key ("infrastructure_id")
  references "public"."phrases"
  ("id") on update no action on delete no action;
