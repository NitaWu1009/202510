alter table "public"."cyber_attack_defense_exercise_se_excluded_ips"
  add constraint "cyber_attack_defense_exercise_se_excluded_ips_cyber_attack_d"
  foreign key ("cyber_attack_defense_exercise_management_id")
  references "public"."cyber_attack_defense_exercise_management"
  ("id") on update restrict on delete restrict;
