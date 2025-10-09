comment on column "public"."onsite_audit_score_item"."aspect" is E'實地稽核評分表小項';
alter table "public"."onsite_audit_score_item" alter column "aspect" drop not null;
alter table "public"."onsite_audit_score_item" add column "aspect" varchar;
