alter table "public"."permission" add constraint "type_check" check (type in ('create', 'update', 'read', 'delete'));
