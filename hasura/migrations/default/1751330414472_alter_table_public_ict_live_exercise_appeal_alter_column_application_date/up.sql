alter table "public"."ict_live_exercise_appeal" alter column "application_date" set default now();
comment on column "public"."ict_live_exercise_appeal"."application_date" is E'申訴日期';
