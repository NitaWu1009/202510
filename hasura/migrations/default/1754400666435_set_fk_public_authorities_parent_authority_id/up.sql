UPDATE authorities SET parent_authority_id = NULL;
alter table "public"."authorities"
  add constraint "authorities_parent_authority_id_fkey"
  foreign key ("parent_authority_id")
  references "public"."authorities"
  ("id") on update restrict on delete restrict;
