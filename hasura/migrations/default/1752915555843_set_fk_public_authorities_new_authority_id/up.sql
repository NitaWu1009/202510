alter table "public"."authorities"
  add constraint "authorities_new_authority_id_fkey"
  foreign key ("new_authority_id")
  references "public"."authorities"
  ("id") on update no action on delete no action;
