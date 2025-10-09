CREATE TRIGGER "trigger_set_taiwan_year"
BEFORE INSERT ON "public"."audit_document"
FOR EACH ROW EXECUTE FUNCTION set_taiwan_year();
