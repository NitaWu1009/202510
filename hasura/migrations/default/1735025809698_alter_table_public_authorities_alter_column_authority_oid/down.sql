comment on column "public"."authorities"."authority_oid" is NULL;
alter table "public"."authorities" alter column "authority_oid" drop not null;
