alter table "public"."audit_session_next_committees" add constraint "check_type" check (type::text = ANY (ARRAY['visitor'::character varying::text, 'committee'::character varying::text]));
