-- Delete committee_type phrases
DELETE FROM public.phrases WHERE code = 'committee_type' AND name IN ('政府機關', '學研機構', '業界專家', '當然委員');

-- Drop committee table
DROP TABLE IF EXISTS public.committee;