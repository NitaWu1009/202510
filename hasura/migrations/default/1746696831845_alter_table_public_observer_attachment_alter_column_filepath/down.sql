alter table "public"."observer_attachment" rename column "fpath" to "filepath";
comment on column "public"."observer_attachment"."filepath" is NULL;
