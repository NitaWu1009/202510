alter table "public"."checklist_entry" add column "checklist_record" json
 null default json_build_array();
