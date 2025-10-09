UPDATE authorities SET report_authority_id = NULL;
alter table "public"."authorities" drop constraint "authorities_parent_authority_id_fkey2",
  add constraint "authorities_report_authority_id_fkey"
  foreign key ("report_authority_id")
  references "public"."authorities"
  ("id") on update restrict on delete restrict;
