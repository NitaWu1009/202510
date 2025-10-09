comment on column "public"."next_observers"."recommended_inquiry_id" is E'下一位觀察員表，用於記錄下一位觀察員的相關資訊';
alter table "public"."next_observers"
  add constraint "next_observers_recommended_inquiry_id_fkey"
  foreign key (recommended_inquiry_id)
  references "public"."recommender_inquiries"
  (id) on update restrict on delete restrict;
alter table "public"."next_observers" alter column "recommended_inquiry_id" drop not null;
alter table "public"."next_observers" add column "recommended_inquiry_id" uuid;
