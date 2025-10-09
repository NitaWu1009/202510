DROP TRIGGER "set_public_checklist_committee_review_opinion_updated_at" ON "public"."checklist_review_opinion";

CREATE TRIGGER "set_public_checklist_review_opinion_updated_at"
BEFORE UPDATE ON "public"."checklist_review_opinion"
FOR EACH ROW EXECUTE FUNCTION set_current_timestamp_updated_at();COMMENT ON TRIGGER "set_public_checklist_review_opinion_updated_at" ON "public"."checklist_review_opinion"
IS E'trigger to set value of column "updated_at" to current timestamp on row update';
