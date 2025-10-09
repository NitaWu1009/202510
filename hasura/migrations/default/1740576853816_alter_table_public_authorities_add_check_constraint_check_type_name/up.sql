alter table "public"."authorities" add constraint "check_type_name" check (type_name::text = ANY (ARRAY['公務機關'::character varying::text, '特定非公務機關'::character varying::text]));
