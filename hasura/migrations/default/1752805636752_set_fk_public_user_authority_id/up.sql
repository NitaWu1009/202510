alter table "public"."user"
  add constraint "user_authority_id_fkey"
  foreign key ("authority_id")
  references "public"."authorities"
  ("id") on update no action on delete no action;
