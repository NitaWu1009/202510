DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.table_constraints
        WHERE constraint_name = 'check_code'
          AND table_name = 'system_logs'
          AND table_schema = 'public'
    ) THEN
        ALTER TABLE public.system_logs DROP CONSTRAINT check_code;
    END IF;
END $$;
alter table "public"."system_logs" add constraint "check_code" check (code::text = ANY (ARRAY['user_import_success'::character varying::text, 'audit_session_export_success'::character varying::text, 'user_export_success'::character varying::text, 'user_import_fail'::character varying::text, 'audit_session_import_success'::character varying::text,'data_search_delete'::character varying::text, 'data_search_import_multi'::character varying::text, 'login_success'::character varying::text, 'login_fail'::character varying::text, 'dongle_login_success'::character varying::text, 'dongle_login_fail'::character varying::text, 'data_search_import'::character varying::text, 'data_search_export'::character varying::text, 'data_search_edit'::character varying::text, 'data_search_download'::character varying::text, 'pre_audit_notification_get_filling_data_success'::character varying::text, 'pre_audit_notification_get_filling_data_fail'::character varying::text]));
