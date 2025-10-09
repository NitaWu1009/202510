CREATE OR REPLACE FUNCTION set_taiwan_year()
RETURNS trigger AS $$
BEGIN
  RAISE NOTICE 'Trigger: created_at = %, taiwan_year = %',
    NEW.created_at,
    EXTRACT(YEAR FROM TIMEZONE('Asia/Taipei', NEW.created_at)) - 1911;

  NEW.taiwan_year := EXTRACT(YEAR FROM TIMEZONE('Asia/Taipei', NEW.created_at)) - 1911;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;
