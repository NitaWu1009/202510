DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1
    FROM information_schema.columns
    WHERE table_name = 'audit_process_management_task'
      AND column_name = 'num_of_not_filled'
  ) THEN
    ALTER TABLE public.audit_process_management_task
    ADD COLUMN num_of_not_filled integer NULL DEFAULT 0;
  END IF;
END
$$;
