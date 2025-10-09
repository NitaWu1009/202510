alter table "public"."inquiry_access_code"
  add constraint "inquiry_access_code_next_observer_session_inquiries_id_fkey"
  foreign key (next_observer_session_inquiries_id)
  references "public"."next_observer_session_inquiries"
  (id) on update restrict on delete restrict;
alter table "public"."inquiry_access_code" alter column "next_observer_session_inquiries_id" drop not null;
alter table "public"."inquiry_access_code" add column "next_observer_session_inquiries_id" uuid;
