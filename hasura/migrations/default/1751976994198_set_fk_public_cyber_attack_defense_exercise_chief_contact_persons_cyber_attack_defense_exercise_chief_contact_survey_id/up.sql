alter table "public"."cyber_attack_defense_exercise_chief_contact_persons"
  add constraint "cyber_attack_defense_exercise_chief_contact_persons_cyber_at2"
  foreign key ("cyber_attack_defense_exercise_chief_contact_survey_id")
  references "public"."cyber_attack_defense_exercise_chief_contact_survey"
  ("id") on update restrict on delete restrict;
