alter table "public"."recommender_inquiries" drop constraint "recommender_inquiries_authority_id_year_key";
alter table "public"."recommender_inquiries" add constraint "recommender_inquiries_authority_id_pre_observer_id_key" unique ("authority_id", "pre_observer_id");
