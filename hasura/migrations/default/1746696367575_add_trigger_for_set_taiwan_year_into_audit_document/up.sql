CREATE OR REPLACE FUNCTION set_taiwan_year()
RETURNS trigger AS $$
BEGIN
  NEW.taiwan_year := EXTRACT(YEAR FROM NEW.created_at AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Taipei') - 1911;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_set_taiwan_year
BEFORE INSERT OR UPDATE ON audit_document
FOR EACH ROW
EXECUTE FUNCTION set_taiwan_year();
