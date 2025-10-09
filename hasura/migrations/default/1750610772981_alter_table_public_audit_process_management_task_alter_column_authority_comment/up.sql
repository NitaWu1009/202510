DO $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM information_schema.columns
    WHERE table_name = 'audit_process_management_task'
      AND column_name = 'authority_comment'
  ) AND NOT EXISTS (
    SELECT 1
    FROM information_schema.columns
    WHERE table_name = 'audit_process_management_task'
      AND column_name = 'authority_note'
  ) THEN
    EXECUTE 'ALTER TABLE public.audit_process_management_task RENAME COLUMN authority_comment TO authority_note';
  END IF;
END
$$;
