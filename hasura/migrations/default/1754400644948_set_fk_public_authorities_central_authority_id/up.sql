UPDATE authorities SET central_authority_id = NULL;
alter table "public"."authorities"
  add constraint "authorities_central_authority_id_fkey"
  foreign key ("central_authority_id")
  references "public"."authorities"
  ("id") on update restrict on delete restrict;
