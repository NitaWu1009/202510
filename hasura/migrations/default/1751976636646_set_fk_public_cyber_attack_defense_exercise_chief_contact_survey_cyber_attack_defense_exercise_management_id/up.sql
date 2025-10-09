alter table "public"."cyber_attack_defense_exercise_chief_contact_survey"
  add constraint "cyber_attack_defense_exercise_chief_contact_survey_cyber_att"
  foreign key ("cyber_attack_defense_exercise_management_id")
  references "public"."cyber_attack_defense_exercise_management"
  ("id") on update restrict on delete restrict;
