alter table "public"."authorities" drop constraint "authorities_report_authority_id_fkey",
  add constraint "authorities_parent_authority_id_fkey2"
  foreign key ("parent_authority_id")
  references "public"."authorities"
  ("id") on update restrict on delete restrict;
