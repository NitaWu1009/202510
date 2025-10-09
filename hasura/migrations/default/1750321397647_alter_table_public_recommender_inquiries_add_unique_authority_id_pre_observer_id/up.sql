alter table "public"."recommender_inquiries" add constraint "recommender_inquiries_authority_id_pre_observer_id_key" unique ("authority_id", "pre_observer_id");
