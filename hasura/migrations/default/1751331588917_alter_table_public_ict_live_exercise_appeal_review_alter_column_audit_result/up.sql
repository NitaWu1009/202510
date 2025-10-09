comment on column "public"."ict_live_exercise_appeal_review"."audit_result" is E'申訴結果: 0: 申訴通過,撤銷此筆攻擊紀錄、1: 申訴不通過,維持此筆攻擊紀錄、2: 其他';
alter table "public"."ict_live_exercise_appeal_review" rename column "audit_result" to "applicant_result";
