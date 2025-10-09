comment on column "public"."ict_live_exercise_appeal_review"."review_status" is E'資通系統實兵演練申訴書審核狀態';
alter table "public"."ict_live_exercise_appeal_review" alter column "review_status" set default false;
alter table "public"."ict_live_exercise_appeal_review" alter column "review_status" drop not null;
alter table "public"."ict_live_exercise_appeal_review" add column "review_status" bool;
