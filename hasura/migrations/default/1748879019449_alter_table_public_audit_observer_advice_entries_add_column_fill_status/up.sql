alter table "public"."audit_observer_advice_entries" add column "fill_status" boolean
 not null default 'False';
