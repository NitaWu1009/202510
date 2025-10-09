alter table "public"."authorities"
  add constraint "authorities_parent_id_fkey"
  foreign key ("parent_id")
  references "public"."authorities"
  ("id") on update no action on delete cascade;
