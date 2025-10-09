alter table "public"."audit_group_setting" add constraint "audit_group_setting_year_audit_group_id_key" unique ("year", "audit_group_id");
