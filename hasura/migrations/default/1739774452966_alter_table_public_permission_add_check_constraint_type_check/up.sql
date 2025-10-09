alter table "public"."permission" drop constraint "type_check";
alter table "public"."permission" add constraint "type_check" check (type::text = ANY (ARRAY['create'::character varying, 'update'::character varying, 'read'::character varying, 'delete'::character varying, 'upsert'::character varying]::text[]));
