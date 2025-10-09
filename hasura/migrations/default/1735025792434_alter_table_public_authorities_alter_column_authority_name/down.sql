comment on column "public"."authorities"."authority_name" is NULL;
alter table "public"."authorities" alter column "authority_name" drop not null;
