alter table "public"."authorities" drop constraint "check_property_name";
alter table "public"."authorities" add constraint "check_ property_name" check (CHECK (property_name::text = ANY (ARRAY['中央機關'::character varying::text, '地方機關'::character varying::text, '行政法人'::character varying::text, '公營事業'::character varying::text, '財團法人'::character varying::text, '民間'::character varying::text])));
