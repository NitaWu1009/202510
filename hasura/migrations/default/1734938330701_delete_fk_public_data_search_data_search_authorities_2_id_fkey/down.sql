alter table "public"."data_search"
  add constraint "data_search_authorities_2_id_fkey"
  foreign key ("authorities_2_id")
  references "public"."authorities"
  ("id") on update no action on delete no action;
