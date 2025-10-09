alter table "public"."next_observers"
  add constraint "next_observers_clothes_size_id_fkey"
  foreign key ("clothes_size_id")
  references "public"."clothes_size"
  ("id") on update restrict on delete restrict;
