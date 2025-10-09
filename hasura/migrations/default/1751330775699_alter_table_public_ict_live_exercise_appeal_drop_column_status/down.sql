comment on column "public"."ict_live_exercise_appeal"."status" is E'資通系統實兵演練申訴書';
alter table "public"."ict_live_exercise_appeal" alter column "status" set default ''pending'::character varying';
alter table "public"."ict_live_exercise_appeal" alter column "status" drop not null;
alter table "public"."ict_live_exercise_appeal" add column "status" varchar;
