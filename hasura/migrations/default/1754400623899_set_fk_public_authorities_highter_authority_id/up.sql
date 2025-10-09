UPDATE authorities SET highter_authority_id = NULL;

alter table "public"."authorities"
  add constraint "authorities_highter_authority_id_fkey"
  foreign key ("highter_authority_id")
  references "public"."authorities"
  ("id") on update restrict on delete restrict;
