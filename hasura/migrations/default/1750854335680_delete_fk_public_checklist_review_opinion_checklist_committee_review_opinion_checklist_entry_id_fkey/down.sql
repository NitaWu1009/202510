alter table "public"."checklist_review_opinion"
  add constraint "checklist_committee_review_opinion_checklist_entry_id_fkey"
  foreign key ("checklist_entry_id")
  references "public"."checklist_entry"
  ("id") on update restrict on delete restrict;
