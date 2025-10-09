alter table "public"."ict_live_exercise_appeal_review" rename column "applicant_result_other" to "audit_comment";
comment on column "public"."ict_live_exercise_appeal_review"."audit_comment" is NULL;
