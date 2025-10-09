-- Remove permissions (in reverse order from creation)
DROP PERMISSION IF EXISTS FOR DELETE ON public.committee_attachment FOR "committee_attachment-upsert-upsert";
DROP PERMISSION IF EXISTS FOR UPDATE ON public.committee_attachment FOR "committee_attachment-upsert-upsert";
DROP PERMISSION IF EXISTS FOR INSERT ON public.committee_attachment FOR "committee_attachment-upsert-upsert";
DROP PERMISSION IF EXISTS FOR SELECT ON public.committee_attachment FOR "committee_attachment-read-read";

-- Remove index
DROP INDEX IF EXISTS committee_attachment_committee_id_idx;

-- Drop table (this will also automatically drop the foreign key constraint)
DROP TABLE IF EXISTS public.committee_attachment;
