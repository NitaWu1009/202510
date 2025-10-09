comment on column "public"."ict_live_exercise_appeal_review"."audit_comment" is E'申訴結果選擇其他時，須在此欄位補充描述';
alter table "public"."ict_live_exercise_appeal_review" rename column "audit_comment" to "applicant_result_other";
