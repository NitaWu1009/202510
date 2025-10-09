comment on column "public"."system_logs"."updated_by" is E'軌跡記錄，記錄每個使用者的新增與修改歷程';
alter table "public"."system_logs" alter column "updated_by" drop not null;
alter table "public"."system_logs" add column "updated_by" varchar;
