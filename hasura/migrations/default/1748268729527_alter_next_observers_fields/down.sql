-- Remove authority_id from recommender_inquiries table
ALTER TABLE "public"."recommender_inquiries" DROP CONSTRAINT "recommender_inquiries_authority_id_fkey";
ALTER TABLE "public"."recommender_inquiries" DROP COLUMN "authority_id";

-- Remove committee_type_id from observer table
ALTER TABLE "public"."observer" DROP CONSTRAINT "observer_committee_type_id_fkey";
ALTER TABLE "public"."observer" DROP COLUMN "committee_type_id";

-- Remove observer_train_status_id from next_observers table
ALTER TABLE "public"."next_observers" DROP CONSTRAINT "next_observers_observer_train_status_id_fkey";
ALTER TABLE "public"."next_observers" DROP COLUMN "observer_train_status_id";

-- Remove mobile_number from next_observers table
ALTER TABLE "public"."next_observers" DROP COLUMN "mobile_number";