alter table "public"."technical_inspection_item" drop constraint "technical_inspection_item_category_id_fkey",
  add constraint "technical_inspection_item_category_id_fkey"
  foreign key ("category_id")
  references "public"."technical_inspection_category"
  ("id") on update restrict on delete restrict;
