alter table "public"."observer_attachment" rename column "fname" to "filename";
comment on column "public"."observer_attachment"."filename" is NULL;
