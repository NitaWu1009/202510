alter table "public"."next_committees"
  add constraint "next_committees_clothes_size_id_fkey"
  foreign key ("clothes_size_id")
  references "public"."clothes_size"
  ("id") on update restrict on delete restrict;
