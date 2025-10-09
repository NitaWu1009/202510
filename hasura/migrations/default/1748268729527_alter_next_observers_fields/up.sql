-- Add mobile_number to next_observers table
ALTER TABLE "public"."next_observers" ADD COLUMN "mobile_number" varchar(20) NULL;

-- Add observer_train_status_id to next_observers table with foreign key constraint
ALTER TABLE "public"."next_observers" ADD COLUMN "observer_train_status_id" uuid NULL;
ALTER TABLE "public"."next_observers" ADD CONSTRAINT "next_observers_observer_train_status_id_fkey" 
  FOREIGN KEY ("observer_train_status_id") REFERENCES "public"."observer_train_status"("id") 
  ON UPDATE RESTRICT ON DELETE RESTRICT;

-- Add committee_type_id to observer table with foreign key constraint
ALTER TABLE "public"."observer" ADD COLUMN "committee_type_id" uuid NULL;
ALTER TABLE "public"."observer" ADD CONSTRAINT "observer_committee_type_id_fkey" 
  FOREIGN KEY ("committee_type_id") REFERENCES "public"."phrases"("id") 
  ON UPDATE RESTRICT ON DELETE RESTRICT;

-- Add authority_id to recommender_inquiries table with foreign key constraint
ALTER TABLE "public"."recommender_inquiries" ADD COLUMN "authority_id" uuid NULL;
ALTER TABLE "public"."recommender_inquiries" ADD CONSTRAINT "recommender_inquiries_authority_id_fkey" 
  FOREIGN KEY ("authority_id") REFERENCES "public"."authorities"("id") 
  ON UPDATE RESTRICT ON DELETE RESTRICT;


comment on column "public"."next_observers"."mobile_number" is E'手機號碼';
comment on column "public"."next_observers"."observer_train_status_id" is E'身份ID';
comment on column "public"."observer"."committee_type_id" is E'分類ID';
comment on column "public"."recommender_inquiries"."authority_id" is E'推薦機關ID';
