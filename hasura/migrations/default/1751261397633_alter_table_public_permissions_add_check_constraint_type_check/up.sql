alter table "public"."permissions" drop constraint "type_check";
alter table "public"."permissions" add constraint "type_check" check (type::text = ANY (ARRAY['page'::character varying::text, 'all'::character varying::text, 'create'::character varying::text, 'update'::character varying::text, 'read'::character varying::text, 'delete'::character varying::text, 'upsert'::character varying::text]));
