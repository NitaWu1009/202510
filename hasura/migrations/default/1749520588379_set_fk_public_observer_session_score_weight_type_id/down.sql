alter table "public"."observer_session_score_weight" drop constraint "observer_session_score_weight_type_id_fkey",
  add constraint "observer_session_score_weight_type_id_fkey"
  foreign key ("type_id")
  references "public"."audit_document_mgmt"
  ("id") on update restrict on delete restrict;
