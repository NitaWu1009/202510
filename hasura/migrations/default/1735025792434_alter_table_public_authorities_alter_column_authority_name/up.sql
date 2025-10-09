alter table "public"."authorities" alter column "authority_name" set not null;
comment on column "public"."authorities"."authority_name" is E'機關名稱';
