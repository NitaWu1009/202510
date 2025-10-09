comment on column "public"."recommender_next_committees"."is_selected" is E'下屆稽核委員推薦資料';
alter table "public"."recommender_next_committees" alter column "is_selected" set default false;
alter table "public"."recommender_next_committees" alter column "is_selected" drop not null;
alter table "public"."recommender_next_committees" add column "is_selected" bool;
