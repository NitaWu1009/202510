comment on column "public"."cyber_attack_defense_exercise_management"."exercise_type" is E'網路攻防演練管理總表';
alter table "public"."cyber_attack_defense_exercise_management" alter column "exercise_type" drop not null;
alter table "public"."cyber_attack_defense_exercise_management" add column "exercise_type" varchar;
