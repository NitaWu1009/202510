alter table "public"."ict_live_exercise_appeal" rename column "ict_live_exercise_appeal_review_id" to "ict_live_exercise_appeal_review_status_id";
comment on column "public"."ict_live_exercise_appeal"."ict_live_exercise_appeal_review_status_id" is E'審核狀態表的id';
