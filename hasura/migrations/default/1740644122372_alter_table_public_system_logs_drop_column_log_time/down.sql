comment on column "public"."system_logs"."log_time" is E'軌跡記錄，記錄每個使用者的新增與修改歷程';
alter table "public"."system_logs" alter column "log_time" set default now();
alter table "public"."system_logs" alter column "log_time" drop not null;
alter table "public"."system_logs" add column "log_time" timestamptz;
