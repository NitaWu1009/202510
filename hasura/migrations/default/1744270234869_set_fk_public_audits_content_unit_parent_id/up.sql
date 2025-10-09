alter table "public"."audits_content_unit"
  add constraint "audits_content_unit_parent_id_fkey"
  foreign key ("parent_id")
  references "public"."audits_content_unit"
  ("id") on update no action on delete cascade;
