alter table "public"."ict_live_exercise_appeal_review" rename column "applicant_result" to "audit_result";
comment on column "public"."ict_live_exercise_appeal_review"."audit_result" is NULL;
